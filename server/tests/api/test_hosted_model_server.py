"""HOST-9: on a hosted server nobody chooses a model server address."""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from sonder.api.app import create_app
from sonder.settings import Settings
from tests.api.test_hosted import invitation, join
from tests.conftest import empty_database, migrate

pytestmark = pytest.mark.integration

ADDRESS = "http://10.0.0.5:1234"
CHOICE = {"address": ADDRESS, "message_type": "openai", "model": "a/model"}


@pytest.fixture
def hosted() -> Iterator[Settings]:
    with empty_database() as settings:
        migrate(settings)
        yield settings.model_copy(update={"hosted": True})


@pytest.fixture
def client(
    hosted: Settings, capsys: pytest.CaptureFixture[str]
) -> Iterator[TestClient]:
    with TestClient(create_app(hosted)) as app:
        join(app, "asha", invitation(hosted, capsys))
        yield app


@pytest.mark.parametrize(
    ("method", "path", "body"),
    [
        ("PUT", "/ai/local", CHOICE),
        ("POST", "/ai/local/models", {"address": ADDRESS}),
        ("POST", "/ai/local/test", CHOICE),
    ],
)
def test_no_address_can_be_used(
    client: TestClient, method: str, path: str, body: dict[str, str]
) -> None:
    assert client.request(method, path, json=body).status_code == 403


def test_the_address_of_the_servers_own_model_is_not_told(client: TestClient) -> None:
    told = client.get("/ai/local").json()

    assert told["address"] == ""
    assert told["can_choose"] is False


def test_there_is_no_choice_of_where_ai_runs(client: TestClient) -> None:
    refused = client.put("/ai/settings/where", json={"runs_on": "computer"})
    told = client.get("/ai/settings").json()

    assert refused.status_code == 403
    assert (told["runs_on"], told["can_choose_where"]) == ("cloud", False)
