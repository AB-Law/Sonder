"""Finds each feature's routes: one file here for each, added by nothing else.

A file in this folder has `add_routes(app, database)`. Start a new feature this
way rather than editing a `routes_*` file that another task may be editing too.
"""

from importlib import import_module
from pkgutil import iter_modules
from typing import Protocol, runtime_checkable

from fastapi import FastAPI

from sonder.database.service import Database


@runtime_checkable
class Feature(Protocol):
    def add_routes(self, app: FastAPI, database: Database) -> None: ...


def add_feature_routes(app: FastAPI, database: Database) -> None:
    """In the order of the file names. A file without `add_routes` is a mistake."""
    for found in iter_modules(__path__, f"{__name__}."):
        module = import_module(found.name)
        if not isinstance(module, Feature):
            raise TypeError(f"{found.name} has no add_routes")
        module.add_routes(app, database)
