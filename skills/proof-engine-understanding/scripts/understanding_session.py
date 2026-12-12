"""Locate Understanding and run the local reader-session checker."""
import sys

from _runtime import configure_runtimes

args = configure_runtimes(list(sys.argv[1:]))

from proof_engine_understanding.understanding import main

if __name__ == "__main__":
    raise SystemExit(main(args))

