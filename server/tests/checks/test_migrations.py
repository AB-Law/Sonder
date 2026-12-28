from pathlib import Path

import pytest

from checks.migrations import VERSIONS, problems_in, read_migration


def write(
    versions: Path, revision: str, down: object, body: str = "", name: str = ""
) -> Path:
    path = versions / (name or f"{revision}_change.py")
    path.write_text(
        f"revision: str = {revision!r}\n"
        f"down_revision: str | None = {down!r}\n"
        f"def upgrade() -> None:\n    {body or 'pass'}\n",
        encoding="utf-8",
    )
    return path


def adds_to(table: str) -> str:
    return f"op.add_column({table!r}, sa.Column('x', sa.String()))"


@pytest.fixture
def versions(tmp_path: Path) -> Path:
    write(tmp_path, "0001", None, "op.create_table('object')")
    write(tmp_path, "issue7", "0001", "op.create_table('note')")
    return tmp_path


def test_accepts_side_by_side_migrations_of_different_tables(versions: Path) -> None:
    write(versions, "issue8", "issue7", adds_to("object"))
    write(versions, "issue9", "issue7", adds_to("note"))
    write(versions, "issue10", ("issue8", "issue9"), adds_to("note"))

    assert problems_in(versions) == []


@pytest.mark.parametrize(
    "change",
    [
        adds_to("note"),
        "op.create_index('ix', 'note', ['x'])",
        "op.drop_index('ix', table_name='note')",
        "op.execute('UPDATE note SET x = 1')",
    ],
)
def test_reports_two_unordered_changes_to_one_table(
    versions: Path, change: str
) -> None:
    write(versions, "issue8", "issue7", adds_to("note"))
    write(versions, "issue9", "issue7", change)

    [problem] = problems_in(versions)

    assert "issue8_change.py and issue9_change.py both change note" in problem


def test_reports_a_new_numbered_migration(versions: Path) -> None:
    write(versions, "0007", "issue7")

    assert problems_in(versions) == [
        "0007_change.py: name the revision after its issue, like issue71"
    ]


def test_reports_a_repeated_revision(versions: Path) -> None:
    write(versions, "issue7", "0001", name="issue7_again.py")

    assert "2 migrations use the revision issue7" in problems_in(versions)


def test_reports_a_migration_that_follows_nothing_known(versions: Path) -> None:
    write(versions, "issue8", "issue6")

    assert problems_in(versions) == [
        "issue8_change.py follows issue6, which does not exist"
    ]


def test_reads_the_tables_a_real_migration_changes() -> None:
    found = read_migration(VERSIONS / "issue171_separate_worlds.py").tables

    assert {"space", "link"} <= found
