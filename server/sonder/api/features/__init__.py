"""Finds each feature's routes: one file here for each, added by nothing else.

A file in this folder has `add_routes(app, database)`, or
`add_routes_with_settings(app, database, settings)` if it needs the settings.
Start a new feature this way rather than editing a `routes_*` file that another
task may be editing too.
"""

from importlib import import_module
from pkgutil import iter_modules
from typing import Protocol, runtime_checkable

from fastapi import FastAPI

from sonder.database.service import Database
from sonder.settings import Settings


@runtime_checkable
class Feature(Protocol):
    def add_routes(self, app: FastAPI, database: Database) -> None: ...


@runtime_checkable
class SettingsFeature(Protocol):
    def add_routes_with_settings(
        self, app: FastAPI, database: Database, settings: Settings
    ) -> None: ...


def add_feature_routes(app: FastAPI, database: Database, settings: Settings) -> None:
    """In the order of the file names. A file that adds no routes is a mistake."""
    for found in iter_modules(__path__, f"{__name__}."):
        module = import_module(found.name)
        if isinstance(module, Feature):
            module.add_routes(app, database)
        elif isinstance(module, SettingsFeature):
            module.add_routes_with_settings(app, database, settings)
        else:
            raise TypeError(f"{found.name} has no add_routes")
