"""Command-line interface for Proof Engine Understanding."""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Callable

from .version import FRAMEWORK_GENERATION, __version__

SESSION_COMMANDS = {"init", "check", "complete", "verify-completion"}


def _session_main(args: list[str]) -> int:
    from .understanding import main as run_session
    return run_session(args)


def _profile() -> tuple[Path, dict]:
    path = Path.home() / ".config" / "proof-engine" / "understanding.private.json"
    selected = os.environ.get("PROOF_ENGINE_UNDERSTANDING_CONFIG")
    if selected is not None:
        if not selected.strip():
            return path, {}
        path = Path(selected).expanduser()
    elif not path.is_file():
        return path, {}
    from .evidence import load_json
    profile = load_json(path)
    if profile.get("schema_version") != 1 or not isinstance(profile.get("instructions", {}), dict):
        raise ValueError("Expected a version 1 Understanding profile")
    return path, profile


def _profile_main(args: list[str]) -> int:
    parser = argparse.ArgumentParser(
        prog="proof-engine-understanding profile",
        description="Inspect optional local Understanding instructions.",
    )
    parser.add_argument("command", choices=("status", "instructions"))
    parser.add_argument("--topic", default="writing")
    parsed = parser.parse_args(args)
    try:
        path, profile = _profile()
        if parsed.command == "status":
            print(json.dumps({
                "configured": bool(profile),
                "schema_version": profile.get("schema_version"),
                "sections": sorted(set(profile) - {"schema_version"}),
            }))
        else:
            values = profile.get("instructions", {}).get(parsed.topic, [])
            if not isinstance(values, list) or not all(isinstance(x, str) and x.strip() for x in values):
                raise ValueError("Instruction paths must be a list of nonempty strings")
            paths = [(path.parent / value).resolve() for value in values]
            if any(not p.is_file() for p in paths):
                raise ValueError("Configured instruction file is missing")
            for item in paths:
                print(item)
    except (ValueError, OSError) as exc:
        raise SystemExit(str(exc)) from exc
    return 0


def _help_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="proof-engine-understanding",
        description=(
            "Proof Engine Understanding 3.0 outcome and reader-session tools."
        ),
    )
    parser.add_argument(
        "--version",
        action="store_true",
        help="show the software and framework versions",
    )
    parser.add_argument(
        "command",
        nargs="?",
        help="session, profile, init, check, complete, or verify-completion",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if args and args[0] in {"--version", "-V"}:
        print(
            f"proof-engine-understanding {__version__} "
            f"(Proof Engine {FRAMEWORK_GENERATION})"
        )
        return 0
    if not args or args[0] in {"--help", "-h"}:
        _help_parser().print_help()
        return 0
    command, remainder = args[0], args[1:]
    dispatch: dict[str, Callable[[list[str]], int]] = {
        "session": _session_main,
        "profile": _profile_main,
    }
    if command in dispatch:
        return dispatch[command](remainder)
    if command in SESSION_COMMANDS:
        return _session_main(args)
    _help_parser().error(f"unknown command: {command}")
    return 2

