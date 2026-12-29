"""What each module keeps for a person, and whether an export holds it.

There is one file for each module, found by itself, so that two tasks do not
edit the same list. A file gives a `HOLDING`.
"""

from collections.abc import Callable
from dataclasses import dataclass
from importlib import import_module
from pkgutil import iter_modules

from fastapi.testclient import TestClient

from sonder.settings import Settings

Write = Callable[[TestClient, Settings], None]


def nothing(client: TestClient, settings: Settings) -> None:
    """For a module with no table that is exported."""


@dataclass(frozen=True)
class Holding:
    # The tables an export must read and an import must put back.
    exported: frozenset[str] = frozenset()
    # The tables that stay behind. Say why in a comment.
    left_out: frozenset[str] = frozenset()
    # Puts at least one row in every exported table. Use your own notes.
    write: Write = nothing


def holdings() -> list[Holding]:
    """Every module's, in the order of their names."""
    found: list[Holding] = []
    for module in sorted(info.name for info in iter_modules(__path__)):
        holding = vars(import_module(f"{__name__}.{module}"))["HOLDING"]
        if not isinstance(holding, Holding):
            raise TypeError(f"{module}.HOLDING is not a Holding")
        found.append(holding)
    return found
