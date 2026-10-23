"""Command-line interface for Proof Engine Understanding."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Callable

from .version import FRAMEWORK_GENERATION, __version__

SESSION_COMMANDS = {"init", "check", "complete", "verify-completion"}


def _dependency_error(exc: ModuleNotFoundError) -> SystemExit:
    if (
        exc.name == "paper_infrastructure"
        or "Paper Infrastructure" in str(exc)
        or "paper-infrastructure" in str(exc)
    ):
        return SystemExit(
            "Paper Infrastructure is required. Install the reviewed "
            "paper-infrastructure component before proof-engine-understanding."
        )
    return SystemExit(str(exc))


def _session_main(args: list[str]) -> int:
    try:
        from .understanding import main as understanding_main
    except ModuleNotFoundError as exc:
        raise _dependency_error(exc) from exc
    return understanding_main(args)


def _profile_main(args: list[str]) -> int:
    parser = argparse.ArgumentParser(
        prog="proof-engine-understanding profile",
        description=(
            "Read Paper Infrastructure's optional local writing and review "
            "profile without exporting private values."
        ),
    )
    parser.add_argument("command", choices=("status", "instructions"))
    parser.add_argument("--topic", default="writing")
    parsed = parser.parse_args(args)
    try:
        from paper_infrastructure.personal_config import (
            instruction_paths,
            load_profile,
        )
    except ModuleNotFoundError as exc:
        raise _dependency_error(exc) from exc
    if parsed.command == "status":
        profile = load_profile()
        print(
            json.dumps(
                {
                    "configured": bool(profile),
                    "schema_version": profile.get("schema_version"),
                    "sections": sorted(
                        key for key in profile if key != "schema_version"
                    ),
                }
            )
        )
    else:
        for path in instruction_paths(parsed.topic):
            print(Path(path))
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

