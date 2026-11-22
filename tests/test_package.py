from __future__ import annotations

import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import paper_infrastructure

from proof_engine_understanding import FRAMEWORK_GENERATION, __version__
from proof_engine_understanding.cli import main

REPO = Path(__file__).resolve().parents[1]
BUILD_SPEC = importlib.util.spec_from_file_location(
    "proof_engine_understanding_build",
    REPO / "scripts" / "build.py",
)
if BUILD_SPEC is None or BUILD_SPEC.loader is None:
    raise RuntimeError("Cannot load build script for packaging tests")
BUILD = importlib.util.module_from_spec(BUILD_SPEC)
BUILD_SPEC.loader.exec_module(BUILD)


class PackageTest(unittest.TestCase):
    def test_private_path_boundary_preserves_public_session_helpers(self) -> None:
        private_paths = (
            ".env",
            ".env.local",
            "settings.private.json",
            "keys/signer.pem",
            "profile/preferences.json",
            "session/reader.json",
            "src/proof_engine_understanding/api-credential.py",
            "scripts/signing.key",
        )
        public_paths = (
            "skills/proof-engine-understanding/scripts/profile.py",
            "skills/proof-engine-understanding/references/session-records.md",
            "tests/test_understanding.py",
        )
        for value in private_paths:
            with self.subTest(private=value):
                self.assertTrue(BUILD._is_private_relative(Path(value)))
        for value in public_paths:
            with self.subTest(public=value):
                self.assertFalse(BUILD._is_private_relative(Path(value)))

    def test_build_environment_disables_default_private_discovery(self) -> None:
        selected = {
            "PAPER_INFRASTRUCTURE_CONFIG": "paper-private.json",
            "PROOF_ENGINE_UNDERSTANDING_CONFIG": "understanding-private.json",
            "PAPER_INFRASTRUCTURE_RUNTIME": "paper-runtime",
            "PROOF_ENGINE_UNDERSTANDING_RUNTIME": "understanding-runtime",
        }
        with patch.dict(os.environ, selected, clear=False):
            environment = BUILD._neutral_environment()
        self.assertEqual(environment["PAPER_INFRASTRUCTURE_CONFIG"], "")
        self.assertEqual(environment["PROOF_ENGINE_UNDERSTANDING_CONFIG"], "")
        self.assertNotIn("PAPER_INFRASTRUCTURE_RUNTIME", environment)
        self.assertNotIn("PROOF_ENGINE_UNDERSTANDING_RUNTIME", environment)

    def test_temp_build_excludes_private_files_from_all_artifacts(self) -> None:
        with tempfile.TemporaryDirectory(prefix="understanding-build-boundary-") as raw:
            root = Path(raw) / "source"
            root.mkdir()
            for source in BUILD._public_paths(REPO):
                destination = root / source.relative_to(REPO)
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, destination)
            fixtures = {
                ".env.local": "PRIVATE_ENV=1\n",
                "settings.private.json": "{}\n",
                "keys/signer.pem": "private key fixture\n",
                "profile/preferences.json": "{}\n",
                "session/reader.json": "{}\n",
                "src/proof_engine_understanding/credential.py": "TOKEN = 'fixture'\n",
                "skills/proof-engine-understanding/private/notes.md": "private\n",
                "scripts/signing.key": "fixture\n",
            }
            for relative, content in fixtures.items():
                path = root / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(content, encoding="utf-8")
            artifacts = BUILD.build_distribution(root, root / "artifacts")
            with zipfile.ZipFile(artifacts["source"]) as archive:
                source_names = archive.namelist()
            with zipfile.ZipFile(artifacts["wheel"]) as archive:
                wheel_names = archive.namelist()
            with tarfile.open(artifacts["sdist"]) as archive:
                sdist_names = archive.getnames()
            manifest_dist = root / "manifest-artifacts"
            subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "build",
                    "--sdist",
                    "--outdir",
                    str(manifest_dist),
                    str(root),
                ],
                env=BUILD._neutral_environment(),
                check=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
            )
            direct_sdist = next(manifest_dist.glob("*.tar.gz"))
            with tarfile.open(direct_sdist) as archive:
                direct_sdist_names = archive.getnames()
            private_markers = tuple(value.casefold() for value in fixtures)
            for label, names in (
                ("source", source_names),
                ("wheel", wheel_names),
                ("sdist", sdist_names),
                ("direct-sdist", direct_sdist_names),
            ):
                lowered = "\n".join(names).casefold()
                for marker in private_markers:
                    with self.subTest(artifact=label, marker=marker):
                        self.assertNotIn(marker, lowered)
            self.assertEqual(len(source_names), 22)
            self.assertTrue(
                any(name.endswith("proof_engine_understanding/understanding.py")
                    for name in wheel_names)
            )
            self.assertTrue(
                any(name.endswith("/skills/proof-engine-understanding/SKILL.md")
                    for name in sdist_names)
            )

    def test_version_identifies_product_and_framework(self) -> None:
        output = io.StringIO()
        with patch("sys.stdout", output):
            self.assertEqual(main(["--version"]), 0)
        self.assertEqual(__version__, "1.0.1")
        self.assertEqual(FRAMEWORK_GENERATION, "3.0")
        self.assertEqual(
            output.getvalue().strip(),
            "proof-engine-understanding 1.0.1 (Proof Engine 3.0)",
        )

    def test_profile_status_reuses_paper_profile_loader(self) -> None:
        with tempfile.TemporaryDirectory(prefix="understanding-profile-") as raw:
            profile = Path(raw) / "paper.private.json"
            profile.write_text(
                json.dumps(
                    {
                        "schema_version": 1,
                        "instructions": {"writing": []},
                    }
                ),
                encoding="utf-8",
            )
            output = io.StringIO()
            with (
                patch.dict(
                    os.environ,
                    {"PAPER_INFRASTRUCTURE_CONFIG": str(profile)},
                    clear=False,
                ),
                patch("sys.stdout", output),
            ):
                self.assertEqual(main(["profile", "status"]), 0)
            report = json.loads(output.getvalue())
            self.assertTrue(report["configured"])
            self.assertEqual(report["sections"], ["instructions"])

    def test_module_entrypoint_accepts_version_without_paper_import(self) -> None:
        environment = os.environ.copy()
        environment["PYTHONPATH"] = str(REPO / "src")
        completed = subprocess.run(
            [sys.executable, "-S", "-m", "proof_engine_understanding", "--version"],
            cwd=Path(tempfile.gettempdir()),
            env=environment,
            text=True,
            encoding="utf-8",
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            check=False,
        )
        self.assertEqual(completed.returncode, 0, completed.stdout)
        self.assertIn("proof-engine-understanding 1.0.1", completed.stdout)

    def test_session_command_fails_clearly_without_paper_component(self) -> None:
        environment = os.environ.copy()
        environment["PYTHONPATH"] = str(REPO / "src")
        completed = subprocess.run(
            [
                sys.executable,
                "-S",
                "-m",
                "proof_engine_understanding",
                "check",
                "--project",
                ".",
                "--session",
                "missing.json",
            ],
            cwd=Path(tempfile.gettempdir()),
            env=environment,
            text=True,
            encoding="utf-8",
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            check=False,
        )
        self.assertNotEqual(completed.returncode, 0)
        self.assertIn("Paper Infrastructure is required", completed.stdout)

    def test_skill_wrapper_accepts_both_explicit_source_runtimes(self) -> None:
        script = (
            REPO
            / "skills"
            / "proof-engine-understanding"
            / "scripts"
            / "profile.py"
        )
        paper_src = Path(paper_infrastructure.__file__).resolve().parents[1]
        environment = os.environ.copy()
        environment["PAPER_INFRASTRUCTURE_CONFIG"] = ""
        completed = subprocess.run(
            [
                sys.executable,
                str(script),
                "--runtime",
                str(REPO / "src"),
                "--paper-runtime",
                str(paper_src),
                "status",
            ],
            cwd=Path(tempfile.gettempdir()),
            env=environment,
            text=True,
            encoding="utf-8",
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            check=False,
        )
        self.assertEqual(completed.returncode, 0, completed.stdout)
        self.assertEqual(
            json.loads(completed.stdout),
            {"configured": False, "schema_version": None, "sections": []},
        )


if __name__ == "__main__":
    unittest.main()
