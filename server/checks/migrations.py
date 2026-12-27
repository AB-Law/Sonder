"""Fail the build when the migrations do not form one line, or are badly named."""

import re
import sys
from collections import Counter
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

VERSIONS = Path(__file__).resolve().parents[1] / "migrations" / "versions"
# Written before migrations were named after their issue. Never add to these.
NUMBERED = frozenset({"0001", "0002", "0003", "0004", "0005", "0006"})
ISSUE_NAME = re.compile(r"issue\d+[a-z]?")


def _assignment(name: str) -> re.Pattern[str]:
    return re.compile(
        rf"""^{name}: [^=]+= (?:None|["'](?P<value>\w+)["'])$""", re.MULTILINE
    )


REVISION = _assignment("revision")
DOWN_REVISION = _assignment("down_revision")


@dataclass(frozen=True)
class Migration:
    path: Path
    revision: str
    down_revision: str | None


def read_migration(path: Path) -> Migration:
    source = path.read_text(encoding="utf-8")
    revision = REVISION.search(source)
    down = DOWN_REVISION.search(source)
    if revision is None or down is None or revision["value"] is None:
        raise ValueError(f"{path.name}: cannot read revision and down_revision")
    return Migration(path, revision["value"], down["value"])


def read_migrations(versions: Path) -> list[Migration]:
    return [read_migration(path) for path in sorted(versions.glob("*.py"))]


def heads(migrations: list[Migration]) -> list[Migration]:
    """The migrations that no other migration comes after."""
    followed = {migration.down_revision for migration in migrations}
    return [m for m in migrations if m.revision not in followed]


def _bad_names(migrations: list[Migration]) -> Iterator[str]:
    for migration in migrations:
        name, revision = migration.path.name, migration.revision
        if revision not in NUMBERED and not ISSUE_NAME.fullmatch(revision):
            yield f"{name}: name the revision after its issue, like issue71"
        if not name.startswith(f"{revision}_"):
            yield f"{name}: the file name must start with {revision}_"


def _repeated_revisions(migrations: list[Migration]) -> Iterator[str]:
    counts = Counter(migration.revision for migration in migrations)
    for revision, count in counts.items():
        if count > 1:
            yield f"{count} migrations use the revision {revision}"


def _split_line(migrations: list[Migration]) -> Iterator[str]:
    ends = heads(migrations)
    if len(ends) > 1:
        names = ", ".join(end.path.name for end in ends)
        yield (
            f"The migrations have {len(ends)} heads: {names}. "
            "Merge origin/main into your branch, then run: make migration-reorder"
        )


def problems_in(versions: Path) -> list[str]:
    migrations = read_migrations(versions)
    return [
        *_bad_names(migrations),
        *_repeated_revisions(migrations),
        *_split_line(migrations),
    ]


def main() -> int:
    problems = problems_in(VERSIONS)
    for problem in problems:
        print(problem)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
