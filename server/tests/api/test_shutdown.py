"""The database is closed when the app stops, even after an error (SQ-2)."""

import asyncio

import pytest

from sonder.api.app import create_app
from sonder.database.service import Database


def test_the_database_is_closed_when_shutdown_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    closed: list[Database] = []

    async def close(database: Database) -> None:
        closed.append(database)

    monkeypatch.setattr(Database, "close", close)
    app = create_app()

    async def stop_with_an_error() -> None:
        async with app.router.lifespan_context(app):
            raise RuntimeError("shutdown failed")

    stopping = stop_with_an_error()
    with pytest.raises(RuntimeError, match="shutdown failed"):
        asyncio.run(stopping)

    assert len(closed) == 1
