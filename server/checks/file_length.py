"""Fail the build when a Python source file is too long."""

import sys
from collections.abc import Iterator
from pathlib import Path

MAX_LINES = 300
SERVER = Path(__file__).resolve().parents[1]
# Tests and migrations are exempt, so they are not listed here.
CHECKED_FOLDERS = ("sonder", "checks", "evals")


def too_long(server: Path) -> Iterator[str]:
    for folder in CHECKED_FOLDERS:
        for path in sorted((server / folder).rglob("*.py")):
            lines = len(path.read_text(encoding="utf-8").splitlines())
            if lines > MAX_LINES:
                name = path.relative_to(server)
                yield f"{name}: {lines} lines, the limit is {MAX_LINES}"


def main() -> int:
    problems = list(too_long(SERVER))
    for problem in problems:
        print(problem)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
