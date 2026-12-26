"""Fail the build when the READMEs are missing, too long or have broken links."""

import re
import sys
from collections.abc import Iterator
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[2]
PACKAGE = Path("server/sonder")
SKIPPED_FOLDERS = frozenset(
    {".git", ".venv", ".pytest_cache", ".ruff_cache", "node_modules"}
)

ROOT_LIMIT = 150
MODULE_LIMIT = 120
FOLDER_LIMIT = 60

LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
EXTERNAL = ("http://", "https://", "mailto:", "#")


def markdown_files(repository: Path) -> Iterator[Path]:
    for path in sorted(repository.rglob("*.md")):
        if SKIPPED_FOLDERS.isdisjoint(path.relative_to(repository).parts):
            yield path


def missing_readmes(repository: Path) -> Iterator[str]:
    """Every package inside server/sonder explains itself."""
    for init in sorted((repository / PACKAGE).rglob("__init__.py")):
        folder = init.parent
        if folder != repository / PACKAGE and not (folder / "README.md").is_file():
            yield f"{folder.relative_to(repository)}: has no README.md"


def line_limit(name: Path) -> int | None:
    """The limit for a Markdown file, or None if it has none."""
    if name == Path("README.md"):
        return ROOT_LIMIT
    if name == Path("server/README.md") or name.parent.parent == PACKAGE:
        return MODULE_LIMIT
    if name.name == "README.md" or name.parent == Path("docs/decisions"):
        return FOLDER_LIMIT
    return None


def long_documents(repository: Path) -> Iterator[str]:
    for path in markdown_files(repository):
        name = path.relative_to(repository)
        limit = line_limit(name)
        lines = len(path.read_text(encoding="utf-8").splitlines())
        if limit is not None and lines > limit:
            yield f"{name}: {lines} lines, the limit is {limit}"


def broken_links(repository: Path) -> Iterator[str]:
    """Links to files must point at something that exists."""
    for path in markdown_files(repository):
        for target in LINK.findall(path.read_text(encoding="utf-8")):
            if target.startswith(EXTERNAL):
                continue
            if not (path.parent / target.split("#")[0]).exists():
                yield f"{path.relative_to(repository)}: broken link to {target}"


def problems_in(repository: Path) -> list[str]:
    return [
        *missing_readmes(repository),
        *long_documents(repository),
        *broken_links(repository),
    ]


def main() -> int:
    problems = problems_in(REPOSITORY)
    for problem in problems:
        print(problem)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
