"""Validate and build the Proof Engine Understanding distribution."""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSION = "1.0.2"
ARCHIVE_ROOT = f"proof-engine-understanding-{VERSION}"
PUBLIC_FILE_NAMES = (
    Path("LICENSE"),
    Path("MANIFEST.in"),
    Path("README.md"),
    Path("PROOF_ENGINE_3_WORKFLOW.md"),
    Path("pyproject.toml"),
)
PUBLIC_TREE_NAMES = (
    Path("src"),
    Path("skills"),
    Path("tests"),
    Path("scripts"),
)
TEXT_SUFFIXES = {".in", ".md", ".py", ".toml", ".txt", ".yaml", ".yml"}
FORBIDDEN_DIRECTORY_NAMES = {
    "_source_snapshot",
    "__pycache__",
    ".pytest_cache",
    ".private",
    "private",
    "profile",
    "profiles",
    "session",
    "sessions",
    "credential",
    "credentials",
    "key",
    "keys",
}
CONFIG_VARIABLES = {
    "PAPER_INFRASTRUCTURE_CONFIG",
    "PROOF_ENGINE_UNDERSTANDING_CONFIG",
}
RUNTIME_VARIABLES = {
    "PAPER_INFRASTRUCTURE_RUNTIME",
    "PROOF_ENGINE_UNDERSTANDING_RUNTIME",
}


def _is_private_relative(relative: Path) -> bool:
    parts = [part.casefold() for part in relative.parts]
    if any(part in FORBIDDEN_DIRECTORY_NAMES for part in parts[:-1]):
        return True
    name = parts[-1]
    tokens = {token for token in re.split(r"[._-]+", name) if token}
    return (
        name.startswith(".env")
        or ".private." in name
        or name.endswith(".private")
        or relative.suffix.casefold() in {".key", ".pem"}
        or bool(tokens.intersection({"credential", "credentials", "key", "keys"}))
    )


def _public_paths(root: Path = ROOT) -> list[Path]:
    root = root.resolve()
    paths = [root / relative for relative in PUBLIC_FILE_NAMES]
    for relative_tree in PUBLIC_TREE_NAMES:
        tree = root / relative_tree
        if not tree.is_dir():
            continue
        paths.extend(
            path
            for path in tree.rglob("*")
            if path.is_file()
            and not _is_private_relative(path.relative_to(root))
            and ".egg-info" not in path.as_posix()
            and not path.name.endswith((".pyc", ".pyo"))
        )
    return sorted(set(paths))


def _validate(paths: list[Path], root: Path = ROOT) -> None:
    root = root.resolve()
    public_files = [root / relative for relative in PUBLIC_FILE_NAMES]
    missing = [
        str(path.relative_to(root)) for path in public_files if not path.is_file()
    ]
    if missing:
        raise SystemExit("Missing public files: " + ", ".join(missing))
    for path in paths:
        resolved = path.resolve()
        try:
            relative = resolved.relative_to(root)
        except ValueError as exc:
            raise SystemExit(f"Public path escapes repository: {resolved}") from exc
        if _is_private_relative(relative):
            raise SystemExit(f"Private path cannot enter public artifacts: {relative}")
        if path.suffix.casefold() in TEXT_SUFFIXES:
            text = path.read_text(encoding="utf-8-sig")
            if re.search(r"(?i)(?<![A-Za-z0-9])[A-Z]:\\", text):
                raise SystemExit(f"Embedded Windows path in public file: {relative}")


def _source_archive(
    paths: list[Path],
    destination: Path,
    root: Path = ROOT,
) -> None:
    root = root.resolve()
    if destination.exists():
        destination.unlink()
    with zipfile.ZipFile(
        destination,
        "w",
        compression=zipfile.ZIP_DEFLATED,
    ) as archive:
        for path in paths:
            relative = path.resolve().relative_to(root).as_posix()
            info = zipfile.ZipInfo(f"{ARCHIVE_ROOT}/{relative}")
            info.date_time = (1980, 1, 1, 0, 0, 0)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            archive.writestr(info, path.read_bytes())


def _neutral_environment() -> dict[str, str]:
    environment = os.environ.copy()
    for name in CONFIG_VARIABLES:
        environment[name] = ""
    for name in RUNTIME_VARIABLES:
        environment.pop(name, None)
    return environment


def _clean_intermediates(root: Path = ROOT) -> None:
    root = root.resolve()
    for relative in (
        Path("build"),
        Path("src") / "proof_engine_understanding.egg-info",
    ):
        target = (root / relative).resolve()
        try:
            target.relative_to(root)
        except ValueError as exc:
            raise RuntimeError(
                f"Refusing cleanup outside repository: {target}"
            ) from exc
        if target.is_dir():
            shutil.rmtree(target)


def _stage_sources(paths: list[Path], source: Path, stage: Path) -> None:
    source = source.resolve()
    stage = stage.resolve()
    for path in paths:
        relative = path.resolve().relative_to(source)
        destination = stage / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, destination)


def build_distribution(root: Path = ROOT, dist: Path | None = None) -> dict[str, Path]:
    root = root.resolve()
    destination = (dist or (root / "dist")).resolve()
    paths = _public_paths(root)
    _validate(paths, root)
    destination.mkdir(parents=True, exist_ok=True)
    _clean_intermediates(root)
    with tempfile.TemporaryDirectory(prefix="proof-engine-understanding-build-") as raw:
        stage = Path(raw) / ARCHIVE_ROOT
        stage.mkdir()
        _stage_sources(paths, root, stage)
        subprocess.run(
            [
                sys.executable,
                "-m",
                "build",
                "--wheel",
                "--sdist",
                "--outdir",
                str(destination),
                str(stage),
            ],
            env=_neutral_environment(),
            check=True,
        )
    source_archive = destination / (
        f"proof-engine-understanding-v{VERSION}-source.zip"
    )
    _source_archive(paths, source_archive, root)
    return {
        "wheel": destination
        / f"proof_engine_understanding-{VERSION}-py3-none-any.whl",
        "sdist": destination / f"proof_engine_understanding-{VERSION}.tar.gz",
        "source": source_archive,
    }


def main() -> int:
    try:
        artifacts = build_distribution()
        public_files = len(_public_paths())
    finally:
        _clean_intermediates()
    print(
        f"build=passed version={VERSION} public_files={public_files} "
        f"source_archive={artifacts['source'].name}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
