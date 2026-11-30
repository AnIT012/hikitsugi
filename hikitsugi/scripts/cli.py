"""CLI entry point for hikitsugi-check."""

from __future__ import annotations

from typing import Sequence

from .check_handoff import main as check_main


def main(argv: Sequence[str] | None = None) -> int:
    return check_main(argv)


if __name__ == "__main__":
    raise SystemExit(main())
