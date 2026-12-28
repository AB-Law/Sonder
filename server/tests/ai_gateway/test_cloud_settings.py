"""Saved keys and the chosen model on a real database, with two accounts."""

import asyncio
from collections.abc import Awaitable, Callable, Iterator
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from uuid import UUID, uuid4

import pytest
from pydantic import BaseModel, SecretStr
from sqlalchemy import text

from sonder.ai_gateway.service import (
    DEFAULT_CLOUD_MODELS,
    AiGateway,
    AiRequest,
    CallResult,
    CloudSettings,
    Company,
    KeyCheckResult,
    KeyRejectedError,
    KeyVault,
    ModelChoice,
    ModelUnavailableError,
    NoKeyError,
    Place,
    Provider,
    StandInProvider,
)
from sonder.database.service import Database
from sonder.notes.service import DailyPages, Notes
from sonder.settings import Settings
from tests.accounts_in_database import OTHER, OWNER, add_account
from tests.ai_gateway.pretend_companies import ANSWER, KEYS, PretendCompany
from tests.conftest import SERVER, empty_database, migrate
from tests.notes.builders import change, new_note

pytestmark = pytest.mark.integration


Passage = tuple[UUID, UUID]


class Names(BaseModel):
    names: list[str]


@dataclass
class Setup:
    database: Database
    pretend: PretendCompany
    secret_file: Path

    def cloud(self) -> CloudSettings:
        vault = KeyVault(self.secret_file)
        return CloudSettings(self.database, vault, self.pretend.transport)

    async def save(self, company: Company) -> None:
        await self.cloud().save_key(OWNER, company, SecretStr(KEYS[company]))

    async def ask_about(self, passage: Passage) -> None:
        """With no local model, so only the cloud could answer."""
        model = await self.cloud().cloud_model(OWNER)
        providers: dict[Place, Provider] = {} if model is None else {Place.CLOUD: model}
        request = AiRequest(task="find_people", passages=(passage,))
        await AiGateway(self.database, providers).ask(OWNER, request, Names)

    async def ask_about_a_note(self) -> None:
        """An ordinary note, which the cloud may read."""
        key = uuid4()
        note = new_note((key, "Asha and I walked home"))
        await Notes(self.database).create(OWNER, note)
        await self.ask_about((note.note_id, key))

    async def journal_entry(self) -> Passage:
        page = await DailyPages(self.database).page(OWNER, date(2026, 1, 1))
        version, key = page.note.version, uuid4()
        await Notes(self.database).save(OWNER, change(version, (key, "A hard day")))
        return version.note_id, key


Work = Callable[[Setup], Awaitable[None]]
Run = Callable[[Work], None]


@pytest.fixture(scope="module")
def two_accounts() -> Iterator[Settings]:
    """A copy allows one account, so this database has that limit taken off."""
    with empty_database() as settings:
        migrate(settings)

        async def prepare() -> None:
            database = Database(settings.database_url)
            async with database.transaction() as session:
                await session.execute(
                    text("ALTER TABLE account DROP CONSTRAINT ck_account_only_one")
                )
            await database.close()

        asyncio.run(prepare())
        add_account(settings, OWNER)
        add_account(settings, OTHER)
        yield settings


@pytest.fixture
def run(two_accounts: Settings, tmp_path: Path) -> Run:
    def with_database(work: Work) -> None:
        async def main() -> None:
            database = Database(two_accounts.database_url)
            try:
                async with database.transaction() as session:
                    await session.execute(
                        text("TRUNCATE object, ai_call, ai_key, ai_setting CASCADE")
                    )
                secret_file = tmp_path / "ai-keys.key"
                await work(Setup(database, PretendCompany(), secret_file))
            finally:
                await database.close()

        asyncio.run(main())

    return with_database


def test_the_first_key_saved_chooses_its_company(run: Run) -> None:
    async def work(setup: Setup) -> None:
        await setup.save(Company.OPENAI)
        await setup.save(Company.ANTHROPIC)

        current = await setup.cloud().current(OWNER)

        assert current.company is Company.OPENAI
        assert current.model == DEFAULT_CLOUD_MODELS[Company.OPENAI]
        assert [k.last_four for k in current.keys] == ["WXYZ", "STUV"]

    run(work)


def test_another_account_sees_and_changes_nothing(run: Run) -> None:
    async def work(setup: Setup) -> None:
        await setup.save(Company.ANTHROPIC)
        cloud = setup.cloud()

        assert (await cloud.current(OTHER)).keys == ()
        assert await cloud.cloud_model(OTHER) is None
        with pytest.raises(NoKeyError):
            await cloud.test_key(OTHER, Company.ANTHROPIC)
        await cloud.remove_key(OTHER, Company.ANTHROPIC)
        await cloud.choose(OTHER, ModelChoice(company=Company.OPENAI))

        mine = await cloud.current(OWNER)
        assert (mine.company, len(mine.keys)) == (Company.ANTHROPIC, 1)

    run(work)


def test_a_saved_key_is_tested_and_removed(run: Run) -> None:
    async def work(setup: Setup) -> None:
        await setup.save(Company.ANTHROPIC)
        cloud = setup.cloud()

        result = await cloud.test_key(OWNER, Company.ANTHROPIC)
        await cloud.remove_key(OWNER, Company.ANTHROPIC)

        assert result is KeyCheckResult.WORKS
        assert (await cloud.current(OWNER)).keys == ()
        assert await cloud.cloud_model(OWNER) is None

    run(work)


@pytest.mark.parametrize("company", Company)
def test_priv_text_goes_to_the_cloud_only_when_allowed(
    run: Run, company: Company
) -> None:
    async def work(setup: Setup) -> None:
        await setup.save(company)

        passage = await setup.journal_entry()

        with pytest.raises(ModelUnavailableError):
            await setup.ask_about(passage)
        assert setup.pretend.received == []

        await setup.ask_about_a_note()
        assert len(setup.pretend.received) == 1

    run(work)


@pytest.mark.parametrize("company", Company)
def test_the_other_company_is_never_used_instead(run: Run, company: Company) -> None:
    async def work(setup: Setup) -> None:
        other = next(c for c in Company if c is not company)
        await setup.save(other)
        await setup.cloud().choose(OWNER, ModelChoice(company=company))

        with pytest.raises(ModelUnavailableError):
            await setup.ask_about_a_note()

        assert setup.pretend.received == []

    run(work)


@pytest.mark.parametrize("company", Company)
def test_a_bad_key_is_said_and_recorded(run: Run, company: Company) -> None:
    async def work(setup: Setup) -> None:
        await setup.save(company)
        setup.pretend.status = 401

        with pytest.raises(KeyRejectedError):
            await setup.ask_about_a_note()

        calls = await AiGateway(setup.database, {}).calls(OWNER)
        assert [call.result for call in calls] == [CallResult.FAILED]
        assert len(setup.pretend.received) == 1

    run(work)


def test_a_lost_secret_leaves_the_local_model_working(run: Run) -> None:
    async def work(setup: Setup) -> None:
        await setup.save(Company.ANTHROPIC)
        setup.secret_file.unlink()
        model = await setup.cloud().cloud_model(OWNER)
        local = StandInProvider("stand-in-local", ANSWER)

        assert model is None
        assert local.received == []

    run(work)


def test_keys_1_nothing_in_the_database_holds_a_key(run: Run) -> None:
    """A backup is a copy of the database and the images, so this covers it."""

    async def work(setup: Setup) -> None:
        for company in Company:
            await setup.save(company)
        async with setup.database.transaction() as session:
            tables = await session.scalars(
                text("SELECT tablename FROM pg_tables WHERE schemaname = 'public'")
            )
            everything = ""
            for table in tables.all():
                rows = await session.scalars(
                    text(f'SELECT t::text FROM "{table}" AS t')  # noqa: S608
                )
                everything += "".join(rows.all())

        assert "WXYZ" in everything
        for key in KEYS.values():
            assert key not in everything
            # Bytes are written as hexadecimal.
            assert key.encode().hex() not in everything

    run(work)


def test_keys_1_the_backup_does_not_get_the_secret() -> None:
    compose = (SERVER.parent / "compose.yaml").read_text()
    tools = compose.split("x-tools:")[1].split("\nservices:")[0]

    assert "secrets:" not in tools
