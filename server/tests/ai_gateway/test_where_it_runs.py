"""The choice of where AI runs: only what was chosen is ever called."""

import asyncio
from collections.abc import Awaitable, Callable, Iterator
from pathlib import Path

import pytest
from pydantic import SecretStr

from sonder.ai_gateway.service import (
    AccountModels,
    CloudSettings,
    Company,
    KeyVault,
    NoKeyError,
    Place,
    RunsOn,
)
from sonder.database.service import Database
from sonder.settings import Settings
from tests.accounts_in_database import OWNER, add_account
from tests.conftest import empty_database, migrate

pytestmark = pytest.mark.integration

KEY = SecretStr("sk-ant-made-up")


@pytest.fixture
def settings(tmp_path: Path) -> Iterator[Settings]:
    with empty_database() as empty:
        migrate(empty)
        add_account(empty)
        yield empty.model_copy(update={"secret_file": tmp_path / "ai.key"})


def run(settings: Settings, work: Callable[[Database], Awaitable[None]]) -> None:
    async def opened() -> None:
        database = Database(settings.database_url)
        try:
            await work(database)
        finally:
            await database.close()

    asyncio.run(opened())


def test_a_saved_key_is_not_used_until_cloud_is_chosen(settings: Settings) -> None:
    async def work(database: Database) -> None:
        cloud = CloudSettings(database, KeyVault(settings.secret_file))
        await cloud.save_key(OWNER, Company.ANTHROPIC, KEY)
        models = AccountModels(database, settings).choosing(Place.CLOUD)

        assert (await cloud.current(OWNER)).runs_on is RunsOn.COMPUTER
        with pytest.raises(NoKeyError):
            await models.gateway(OWNER)

        await cloud.set_runs_on(OWNER, RunsOn.CLOUD)
        await models.gateway(OWNER)

    run(settings, work)
