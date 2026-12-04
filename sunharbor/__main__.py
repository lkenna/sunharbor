"""Module entry point for `python3 -m sunharbor`."""

from __future__ import annotations

import sys

from sunharbor.cli import main

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
