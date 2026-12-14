"""Command-line entrypoint (`python3 -m monet`)."""
from __future__ import annotations

import sys

from .cli import main

if __name__ == "__main__":
    sys.exit(main())
