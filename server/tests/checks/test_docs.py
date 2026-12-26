from pathlib import Path

from checks.docs import problems_in


def write(repository: Path, name: str, content: str) -> None:
    path = repository / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def test_accepts_a_documented_module(tmp_path: Path) -> None:
    write(tmp_path, "server/sonder/notes/__init__.py", "")
    write(tmp_path, "server/sonder/notes/README.md", "[code](__init__.py)")

    assert problems_in(tmp_path) == []


def test_reports_a_module_without_a_readme(tmp_path: Path) -> None:
    write(tmp_path, "server/sonder/notes/__init__.py", "")

    assert problems_in(tmp_path) == ["server/sonder/notes: has no README.md"]


def test_reports_a_broken_link(tmp_path: Path) -> None:
    write(tmp_path, "README.md", "[gone](missing.md) [web](https://example.com)")

    assert problems_in(tmp_path) == ["README.md: broken link to missing.md"]


def test_reports_a_readme_that_is_too_long(tmp_path: Path) -> None:
    write(tmp_path, "README.md", "line\n" * 151)

    assert problems_in(tmp_path) == ["README.md: 151 lines, the limit is 150"]


def test_ignores_readmes_of_installed_libraries(tmp_path: Path) -> None:
    write(tmp_path, "web/node_modules/library/README.md", "[gone](missing.md)")

    assert problems_in(tmp_path) == []
