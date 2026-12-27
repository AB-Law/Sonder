from pathlib import Path

import pytest

from checks.migrations import problems_in, read_migration
from checks.reorder_migration import reorder

ON_MAIN = frozenset({"0001_first.py", "issue7_second.py"})


def write(versions: Path, name: str, revision: str, down: str | None) -> Path:
    path = versions / name
    after = "None" if down is None else f'"{down}"'
    path.write_text(
        f'revision: str = "{revision}"\ndown_revision: str | None = {after}\n',
        encoding="utf-8",
    )
    return path


@pytest.fixture
def versions(tmp_path: Path) -> Path:
    write(tmp_path, "0001_first.py", "0001", None)
    write(tmp_path, "issue7_second.py", "issue7", "0001")
    return tmp_path


def test_accepts_one_line_of_migrations(versions: Path) -> None:
    assert problems_in(versions) == []


def test_reports_two_heads_and_how_to_fix_them(versions: Path) -> None:
    write(versions, "issue9_third.py", "issue9", "0001")

    [problem] = problems_in(versions)

    assert "2 heads: issue7_second.py, issue9_third.py" in problem
    assert "make migration-reorder" in problem


def test_reports_a_new_numbered_migration(versions: Path) -> None:
    write(versions, "0007_third.py", "0007", "issue7")

    assert problems_in(versions) == [
        "0007_third.py: name the revision after its issue, like issue71"
    ]


def test_reports_a_repeated_revision(versions: Path) -> None:
    write(versions, "issue7_again.py", "issue7", "issue7")

    assert "2 migrations use the revision issue7" in problems_in(versions)


def test_moves_the_new_migration_after_the_newest_on_main(versions: Path) -> None:
    first = write(versions, "issue9_third.py", "issue9", "0001")
    second = write(versions, "issue9b_more.py", "issue9b", "issue9")

    reorder(versions, ON_MAIN)

    assert read_migration(first).down_revision == "issue7"
    assert read_migration(second).down_revision == "issue9"
    assert problems_in(versions) == []


def test_refuses_before_main_is_merged_in(versions: Path) -> None:
    with pytest.raises(ValueError, match="Merge origin/main"):
        reorder(versions, ON_MAIN | {"issue8_missing.py"})
