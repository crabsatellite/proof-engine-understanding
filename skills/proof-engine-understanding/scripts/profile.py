"""Read Paper Infrastructure's optional writing and review profile."""
import sys

from _runtime import configure_runtimes

args = configure_runtimes(list(sys.argv[1:]))

from proof_engine_understanding.cli import main

if __name__ == "__main__":
    raise SystemExit(main(["profile", *args]))

