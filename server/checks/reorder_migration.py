"""Put this branch's new migration after the newest one on main.

Reads the file names of main's migrations from standard input, one per line.
Run it with: make migration-reorder
"""

import sys
from pathlib import Path

from checks.migrations import (
    DOWN_REVISION,
    VERSIONS,
    Migration,
    heads,
    read_migrations,
)


def _first_new(new: list[Migration]) -> Migration:
    """The one new migration that does not follow another new one."""
    revisions = {migration.revision for migration in new}
    first = [m for m in new if m.down_revision not in revisions]
    if len(first) != 1:
        names = ", ".join(migration.path.name for migration in first)
        raise ValueError(f"Chain your new migrations to each other first: {names}")
    return first[0]


def reorder(versions: Path, on_main: frozenset[str]) -> str:
    """Rewrite one down_revision if needed, and say what happened."""
    migrations = read_migrations(versions)
    missing = on_main - {migration.path.name for migration in migrations}
    if not on_main or missing:
        raise ValueError("Merge origin/main into your branch first.")
    new = [m for m in migrations if m.path.name not in on_main]
    if not new:
        return "This branch has no new migration."
    newest = heads([m for m in migrations if m.path.name in on_main])
    if len(newest) != 1:
        raise ValueError("main itself has more than one head. Fix main first.")
    first = _first_new(new)
    if first.down_revision == newest[0].revision:
        return f"{first.path.name} already follows main."
    source = first.path.read_text(encoding="utf-8")
    line = f'down_revision: str | None = "{newest[0].revision}"'
    first.path.write_text(DOWN_REVISION.sub(line, source), encoding="utf-8")
    return f"{first.path.name} now follows {newest[0].path.name}."


def main() -> int:
    on_main = frozenset(
        Path(line).name for line in sys.stdin.read().split() if line.endswith(".py")
    )
    try:
        print(reorder(VERSIONS, on_main))
    except ValueError as problem:
        print(problem)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
