"""Fail the build when migrations are badly named, or could clash with each other.

Migrations may run side by side, as two branches each add one. That is safe
only while two that have no set order change different tables.
"""

import ast
import re
import sys
from collections import Counter
from collections.abc import Iterator
from dataclasses import dataclass
from itertools import combinations
from pathlib import Path

from pydantic import TypeAdapter

VERSIONS = Path(__file__).resolve().parents[1] / "migrations" / "versions"
# Written before migrations were named after their issue. Never add to these.
NUMBERED = frozenset({"0001", "0002", "0003", "0004", "0005", "0006"})
ISSUE_NAME = re.compile(r"issue\d+[a-z]?")
# Which argument of an Alembic operation names the table it changes.
_TABLE_ARGUMENT = {
    "create_table": 0,
    "drop_table": 0,
    "rename_table": 0,
    "add_column": 0,
    "drop_column": 0,
    "alter_column": 0,
    "create_index": 1,
    "drop_index": 1,
    "create_check_constraint": 1,
    "create_unique_constraint": 1,
    "create_primary_key": 1,
    "create_foreign_key": 1,
    "drop_constraint": 1,
}
# Tables changed by SQL written out by hand.
_SQL_CHANGE = re.compile(r"\b(?:ALTER TABLE|UPDATE|INSERT INTO|DELETE FROM) ([a-z_]+)")


@dataclass(frozen=True)
class Migration:
    path: Path
    revision: str
    follows: tuple[str, ...]
    tables: frozenset[str]


def read_migration(path: Path) -> Migration:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    values = dict(_assignments(tree))
    revision = values.get("revision")
    if not isinstance(revision, str) or "down_revision" not in values:
        raise ValueError(f"{path.name}: cannot read revision and down_revision")
    return Migration(
        path, revision, _names(values["down_revision"]), frozenset(_tables(tree))
    )


def _assignments(tree: ast.Module) -> Iterator[tuple[str, object]]:
    for node in tree.body:
        if not isinstance(node, ast.AnnAssign) or not isinstance(node.target, ast.Name):
            continue
        if node.target.id in ("revision", "down_revision") and node.value:
            yield node.target.id, ast.literal_eval(node.value)


def _names(down_revision: object) -> tuple[str, ...]:
    """Alembic allows none, one name or several."""
    if isinstance(down_revision, str):
        return (down_revision,)
    return TypeAdapter(tuple[str, ...]).validate_python(down_revision or ())


def _tables(tree: ast.Module) -> Iterator[str]:
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            yield from _table_of_operation(node)
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            yield from _SQL_CHANGE.findall(node.value)


def _table_of_operation(call: ast.Call) -> Iterator[str]:
    if not isinstance(call.func, ast.Attribute):
        return
    position = _TABLE_ARGUMENT.get(call.func.attr)
    if position is None:
        return
    named = [word.value for word in call.keywords if word.arg == "table_name"]
    for argument in [*call.args[position : position + 1], *named]:
        if isinstance(argument, ast.Constant) and isinstance(argument.value, str):
            yield argument.value


def read_migrations(versions: Path) -> list[Migration]:
    return [read_migration(path) for path in sorted(versions.glob("*.py"))]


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


def _earlier(migration: Migration, by_revision: dict[str, Migration]) -> set[str]:
    """The revisions that are certain to have run before this one."""
    found: set[str] = set()
    waiting = list(migration.follows)
    while waiting:
        name = waiting.pop()
        if name not in found and name in by_revision:
            found.add(name)
            waiting.extend(by_revision[name].follows)
    return found


def _clashes(migrations: list[Migration]) -> Iterator[str]:
    by_revision = {migration.revision: migration for migration in migrations}
    earlier = {m.revision: _earlier(m, by_revision) for m in migrations}
    for one, other in combinations(migrations, 2):
        ordered = (
            one.revision in earlier[other.revision]
            or other.revision in earlier[one.revision]
        )
        shared = one.tables & other.tables
        if not ordered and shared:
            yield (
                f"{one.path.name} and {other.path.name} both change "
                f"{', '.join(sorted(shared))}, in no set order. Set the newer "
                "one's down_revision to the other's revision."
            )


def _unknown_names(migrations: list[Migration]) -> Iterator[str]:
    known = {migration.revision for migration in migrations}
    for migration in migrations:
        for name in migration.follows:
            if name not in known:
                yield f"{migration.path.name} follows {name}, which does not exist"


def problems_in(versions: Path) -> list[str]:
    migrations = read_migrations(versions)
    return [
        *_bad_names(migrations),
        *_repeated_revisions(migrations),
        *_unknown_names(migrations),
        *_clashes(migrations),
    ]


def main() -> int:
    problems = problems_in(VERSIONS)
    for problem in problems:
        print(problem)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
