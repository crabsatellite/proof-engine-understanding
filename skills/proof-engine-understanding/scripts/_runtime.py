"""Select Understanding and Paper Infrastructure runtimes without fixed paths."""
from __future__ import annotations

import importlib.util
import json
import os
from pathlib import Path

UNDERSTANDING_CONFIG_ENV = "PROOF_ENGINE_UNDERSTANDING_CONFIG"
UNDERSTANDING_RUNTIME_ENV = "PROOF_ENGINE_UNDERSTANDING_RUNTIME"
PAPER_CONFIG_ENV = "PAPER_INFRASTRUCTURE_CONFIG"
PAPER_RUNTIME_ENV = "PAPER_INFRASTRUCTURE_RUNTIME"


def _pop_option(args: list[str], name: str) -> str | None:
    for index, value in enumerate(args):
        if value == name:
            if index + 1 >= len(args):
                raise SystemExit(f"{name} needs a directory")
            selected = args[index + 1]
            del args[index : index + 2]
            return selected
        prefix = name + "="
        if value.startswith(prefix):
            selected = value[len(prefix) :]
            if not selected:
                raise SystemExit(f"{name} needs a directory")
            del args[index]
            return selected
    return None


def _profile_path(environment: str, default_name: str) -> Path | None:
    explicit = os.environ.get(environment)
    if explicit is not None:
        return Path(explicit).expanduser() if explicit.strip() else None
    candidate = Path.home() / ".config" / "proof-engine" / default_name
    return candidate if candidate.is_file() else None


def _runtime_from_profile(path: Path | None, label: str) -> Path | None:
    if path is None:
        return None
    try:
        value = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as exc:
        raise SystemExit(f"Cannot read selected {label} runtime configuration") from exc
    if not isinstance(value, dict) or value.get("schema_version") != 1:
        raise SystemExit(f"{label} runtime configuration schema_version must be 1")
    runtime = value.get("runtime", {})
    if not isinstance(runtime, dict):
        raise SystemExit(f"{label} runtime configuration runtime must be an object")
    selected = runtime.get("path")
    if selected is None:
        return None
    if not isinstance(selected, str) or not selected.strip():
        raise SystemExit(f"{label} runtime.path must be a nonempty string")
    return Path(selected).expanduser()


def _module_in(runtime: Path, package: str, module: str) -> bool:
    return (runtime / package / f"{module}.py").is_file()


def _select_source(
    candidates: list[Path],
    *,
    package: str,
    module: str,
    explicit: bool,
    missing: str,
) -> Path | None:
    for candidate in candidates:
        runtime = candidate.resolve()
        if _module_in(runtime, package, module):
            return runtime
        if explicit:
            raise SystemExit(f"Selected runtime does not provide {package}.{module}: {runtime}")
    if importlib.util.find_spec(package) is not None:
        return None
    raise SystemExit(missing)


def configure_runtimes(raw_args: list[str]) -> list[str]:
    args = list(raw_args)
    explicit_understanding = _pop_option(args, "--runtime")
    explicit_paper = _pop_option(args, "--paper-runtime")
    project: Path | None = None
    if "--project" in args:
        index = args.index("--project")
        if index + 1 < len(args):
            project = Path(args[index + 1]).expanduser()

    understanding_candidates: list[Path] = []
    understanding_strict = False
    if explicit_understanding:
        understanding_candidates.append(Path(explicit_understanding).expanduser())
        understanding_strict = True
    elif os.environ.get(UNDERSTANDING_RUNTIME_ENV):
        understanding_candidates.append(
            Path(os.environ[UNDERSTANDING_RUNTIME_ENV]).expanduser()
        )
        understanding_strict = True
    else:
        configured = _runtime_from_profile(
            _profile_path(
                UNDERSTANDING_CONFIG_ENV,
                "understanding.private.json",
            ),
            "Proof Engine Understanding",
        )
        if configured is not None:
            understanding_candidates.append(configured)
            understanding_strict = True
        understanding_candidates.append(Path(__file__).resolve().parents[3] / "src")
        if project is not None:
            understanding_candidates.append(
                project / ".proof-engine-understanding" / "runtime"
            )

    paper_candidates: list[Path] = []
    paper_strict = False
    if explicit_paper:
        paper_candidates.append(Path(explicit_paper).expanduser())
        paper_strict = True
    elif os.environ.get(PAPER_RUNTIME_ENV):
        paper_candidates.append(Path(os.environ[PAPER_RUNTIME_ENV]).expanduser())
        paper_strict = True
    else:
        configured = _runtime_from_profile(
            _profile_path(
                PAPER_CONFIG_ENV,
                "paper-infrastructure.private.json",
            ),
            "Paper Infrastructure",
        )
        if configured is not None:
            paper_candidates.append(configured)
            paper_strict = True
        if project is not None:
            paper_candidates.append(project / ".paper-infrastructure" / "runtime")

    understanding_runtime = _select_source(
        understanding_candidates,
        package="proof_engine_understanding",
        module="understanding",
        explicit=understanding_strict,
        missing=(
            "Proof Engine Understanding runtime is unavailable. Install "
            "proof-engine-understanding or select its src directory with "
            "--runtime or understanding.private.json."
        ),
    )
    paper_runtime = _select_source(
        paper_candidates,
        package="paper_infrastructure",
        module="verification_receipt",
        explicit=paper_strict,
        missing=(
            "Paper Infrastructure is unavailable. Install the reviewed "
            "paper-infrastructure component first, or select its src/runtime "
            "directory with --paper-runtime or the existing Paper profile."
        ),
    )
    for runtime in (paper_runtime, understanding_runtime):
        if runtime is not None:
            os.sys.path.insert(0, str(runtime))
    return args

