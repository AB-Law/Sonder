"""A rebuild cancelled in the very moment it is started."""

from uuid import UUID

import pytest
from fastapi.testclient import TestClient

from sonder.accounts.service import AccountId
from sonder.api.app import create_app
from sonder.api.session import COOKIE_NAME
from sonder.graph.result_set_service import ResultSets
from tests.two_accounts import MINE, two_signed_in_accounts

pytestmark = pytest.mark.integration


def test_a_cancel_as_it_starts_stands_and_is_no_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    start = ResultSets.start

    async def cancelled_at_once(sets: ResultSets, owner: AccountId) -> UUID:
        set_id = await start(sets, owner)
        await sets.discard(owner, set_id)
        return set_id

    monkeypatch.setattr(ResultSets, "start", cancelled_at_once)
    with (
        two_signed_in_accounts() as settings,
        TestClient(create_app(settings), cookies={COOKIE_NAME: MINE}) as client,
    ):
        started = client.post("/ai/rebuild", json={"choice": "local"})

        assert started.status_code == 204
        assert client.get("/ai/rebuild").json()["state"] == "none"
