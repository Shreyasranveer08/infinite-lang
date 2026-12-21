"""Allow running Infinite via `python -m infinite`."""

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
