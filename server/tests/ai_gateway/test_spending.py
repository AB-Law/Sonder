"""COST-1: the monthly cap, on a real database."""

import asyncio

import httpx2
import pytest
from pydantic import SecretStr
from sqlalchemy import text

from sonder.ai_gateway.cloud import CloudProvider
from sonder.ai_gateway.service import (
    AiGateway,
    AiRequest,
    CallResult,
    CapReachedError,
    CloudSettings,
    Company,
    KeyRejectedError,
    KeyVault,
    ModelChoice,
    ModelTimeoutError,
    ModelUnavailableError,
    Place,
    Prompt,
    Provider,
    Reply,
    StandInProvider,
    UnpricedModelError,
    Usage,
)
from sonder.database.service import Database
from sonder.settings import Settings
from tests.accounts_in_database import OTHER, OWNER
from tests.ai_gateway.pretend_companies import KEYS, PretendCompany
from tests.ai_gateway.test_gateway import (
    ANSWER,
    Names,
    Passage,
    Run,
    Setup,
    run,
    two_accounts,
    written,
)

__all__ = ["run", "two_accounts"]
pytestmark = pytest.mark.integration

# Room for one call to the default model, not for two.
ONE_CALL = 12_000


async def cap(database: Database, microdollars: int) -> None:
    async with database.transaction() as session:
        await session.execute(text("DELETE FROM ai_setting"))
        await session.execute(
            text("INSERT INTO ai_setting VALUES (:owner, 'anthropic', '', :cap)"),
            {"owner": OWNER, "cap": microdollars},
        )


async def spent(database: Database, owner: int = OWNER) -> int:
    async with database.transaction() as session:
        total = await session.scalar(
            text("SELECT sum(cost_microdollars) FROM ai_call WHERE owner_id = :o"),
            {"o": owner},
        )
    return int(total or 0)


def cloud_only(setup: Setup, provider: Provider | None = None) -> AiGateway:
    return setup.gateway({Place.CLOUD: provider or setup.cloud})


async def story(setup: Setup) -> Passage:
    _, passage = await written(setup.database, "A story")
    return passage


class Slow:
    """Answers only after others have had their turn."""

    model = "claude-haiku-5-5"
    price = StandInProvider("").price
    calls = 0

    async def complete(self, prompt: Prompt) -> Reply:
        self.calls += 1
        await asyncio.sleep(0.2)
        return Reply(answer=ANSWER, usage=Usage(input_tokens=10, output_tokens=10))


def test_cost_1_at_the_cap_no_more_cloud_calls_are_made(run: Run) -> None:
    async def work(setup: Setup) -> None:
        passage = await story(setup)
        await cap(setup.database, 100)

        with pytest.raises(CapReachedError):
            await setup.ask(passage, gateway=cloud_only(setup))

        assert setup.cloud.received == []
        assert await setup.gateway().calls(OWNER) == ()

    run(work)


def test_cost_1_at_the_cap_the_local_model_answers(run: Run) -> None:
    async def work(setup: Setup) -> None:
        passage = await story(setup)
        await cap(setup.database, 100)

        await setup.ask(passage)

        assert (len(setup.cloud.received), len(setup.local.received)) == (0, 1)
        (call,) = await setup.gateway().calls(OWNER)
        assert (call.place, call.usage.cost_microdollars) == (Place.LOCAL, 0)

    run(work)


def test_cost_1_two_calls_at_once_cannot_both_pass_the_cap(run: Run) -> None:
    async def work(setup: Setup) -> None:
        passage = await story(setup)
        await cap(setup.database, ONE_CALL)
        slow = Slow()
        gateway = cloud_only(setup, slow)
        request = AiRequest(task="find_people", passages=(passage,))

        results = await asyncio.gather(
            gateway.ask(OWNER, request, Names),
            gateway.ask(OWNER, request, Names),
            return_exceptions=True,
        )

        assert slow.calls == 1
        assert sorted(type(r).__name__ for r in results) == [
            "CapReachedError",
            "Names",
        ]
        # The reserved cost has been replaced by the real one.
        assert await spent(setup.database) == 6

    run(work)


def test_cost_1_a_new_month_starts_again(run: Run) -> None:
    async def work(setup: Setup) -> None:
        passage = await story(setup)
        await setup.ask(passage)
        async with setup.database.transaction() as session:
            await session.execute(
                text("UPDATE ai_call SET cost_microdollars = 5000000")
            )
        with pytest.raises(CapReachedError):
            await setup.ask(passage, gateway=cloud_only(setup))

        async with setup.database.transaction() as session:
            await session.execute(
                text(
                    "UPDATE ai_call SET created_at = "
                    "date_trunc('month', now(), 'UTC') - interval '1 second'"
                )
            )
        await setup.ask(passage, gateway=cloud_only(setup))

        assert len(setup.cloud.received) == 2

    run(work)


def test_cost_1_you_are_told_and_each_account_has_its_own_cap(
    run: Run, two_accounts: Settings, tmp_path_factory: pytest.TempPathFactory
) -> None:
    vault = KeyVault(tmp_path_factory.mktemp("secret") / "key")

    async def work(setup: Setup) -> None:
        settings = CloudSettings(setup.database, vault)
        await setup.ask(await story(setup))
        assert not (await settings.spending(OWNER)).paused
        async with setup.database.transaction() as session:
            await session.execute(
                text("UPDATE ai_call SET cost_microdollars = 5000000")
            )

        mine = await settings.spending(OWNER)
        theirs = await settings.spending(OTHER)

        assert (mine.spent_microdollars, mine.paused) == (5_000_000, True)
        assert (theirs.spent_microdollars, theirs.paused) == (0, False)
        assert mine.cap_microdollars == 5_000_000
        assert mine.resets_on.day == 1

    run(work)


@pytest.mark.parametrize(
    ("status", "error"),
    [(429, ModelUnavailableError), (401, KeyRejectedError)],
)
def test_a_call_that_is_not_charged_for_costs_nothing(
    run: Run, status: int, error: type[Exception]
) -> None:
    async def work(setup: Setup) -> None:
        provider = company(PretendCompany(status))

        with pytest.raises(error):
            await setup.ask(await story(setup), gateway=cloud_only(setup, provider))

        assert await spent(setup.database) == 0

    run(work)


def test_a_call_that_times_out_keeps_its_reserved_cost(run: Run) -> None:
    def too_slow(request: httpx2.Request) -> httpx2.Response:
        raise httpx2.ReadTimeout("too slow", request=request)

    async def work(setup: Setup) -> None:
        pretend = PretendCompany()
        pretend.transport = httpx2.MockTransport(too_slow)
        gateway = cloud_only(setup, company(pretend))

        with pytest.raises(ModelTimeoutError):
            await setup.ask(await story(setup), gateway=gateway)

        (call,) = await gateway.calls(OWNER)
        assert call.result is CallResult.FAILED
        assert call.usage.cost_microdollars > 0

    run(work)


def test_a_real_provider_records_what_the_company_counted(run: Run) -> None:
    async def work(setup: Setup) -> None:
        gateway = cloud_only(setup, company(PretendCompany()))

        await setup.ask(await story(setup), gateway=gateway)

        (call,) = await gateway.calls(OWNER)
        assert call.usage == Usage(
            input_tokens=12, output_tokens=7, cost_microdollars=5
        )

    run(work)


def test_a_model_without_a_price_is_never_called(
    run: Run, tmp_path_factory: pytest.TempPathFactory
) -> None:
    vault = KeyVault(tmp_path_factory.mktemp("secret") / "key")

    async def work(setup: Setup) -> None:
        unpriced = StandInProvider("claude-new-9", ANSWER, price=None)
        with pytest.raises(UnpricedModelError):
            await setup.ask(await story(setup), gateway=cloud_only(setup, unpriced))
        with pytest.raises(UnpricedModelError):
            await CloudSettings(setup.database, vault).choose(
                OWNER, ModelChoice(company=Company.ANTHROPIC, model="claude-new-9")
            )

        assert unpriced.received == []

    run(work)


def company(pretend: PretendCompany) -> CloudProvider:
    key = SecretStr(KEYS[Company.ANTHROPIC])
    return CloudProvider(Company.ANTHROPIC, "claude-haiku-5-5", key, pretend.transport)
