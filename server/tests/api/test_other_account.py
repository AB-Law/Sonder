"""HOST-16: no route gives one account another's data, or lets it change it."""

import io
from collections.abc import Iterator
from uuid import uuid4
from zipfile import ZipFile

import pytest
from fastapi.testclient import TestClient
from httpx2 import Response
from sqlalchemy import create_engine, select, text

from sonder.accounts.passwords import hash_password
from sonder.api.app import create_app
from sonder.api.session import COOKIE_NAME, PUBLIC_PATHS
from sonder.database.owned_rows_service import owned_by
from sonder.database.service import Base, sqlalchemy_url
from sonder.settings import Settings
from tests.api.other_account_calls import Ids, calls
from tests.library.holdings import graph, holdings
from tests.library.writing import document, paragraph
from tests.two_accounts import MINE, THEIRS, two_signed_in_accounts

pytestmark = pytest.mark.integration

# A word that is only in what the first account wrote.
SECRET = "zebrafinch"
Rows = dict[str, list[str]]


@pytest.fixture
def settings(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Settings]:
    files = tmp_path_factory.mktemp("files")
    with two_signed_in_accounts() as database:
        _give_passwords(database)
        yield database.model_copy(update={"files_dir": files, "hosted": True})


def _give_passwords(settings: Settings) -> None:
    """Deleting an account checks one."""
    engine = create_engine(sqlalchemy_url(settings.database_url))
    with engine.begin() as connection:
        hashed = {"hashed": hash_password("a short sentence works")}
        connection.execute(text("UPDATE account SET password_hash = :hashed"), hashed)
    engine.dispose()


def owner_rows(settings: Settings) -> Rows:
    """Every row of the first account, from every table that has owners."""
    engine = create_engine(sqlalchemy_url(settings.database_url))
    found: Rows = {}
    with engine.connect() as connection:
        for table in Base.metadata.sorted_tables:
            owned = owned_by(table, 1)
            if owned is not None:
                rows = connection.execute(select(table).where(owned))
                found[table.name] = sorted(repr(tuple(row)) for row in rows)
    engine.dispose()
    return found


def write_secrets(client: TestClient, ids: Ids) -> None:
    """Puts the word in a note, its space, its tag and its type."""
    version = {
        "version_id": str(uuid4()),
        "based_on_id": client.get(f"/notes/{ids['note_id']}").json()["version"]["id"],
        "content": document(paragraph(SECRET, ids["passage_id"])),
    }
    assert client.post(f"/notes/{ids['note_id']}/versions", json=version).is_success
    space = f"/spaces/{ids['space_id']}/name"
    assert client.put(space, json={"name": SECRET}).is_success
    tag = {"id": str(uuid4()), "name": SECRET}
    assert client.post("/tags", json=tag).is_success
    assert client.put(f"/tags/{tag['id']}/notes/{ids['note_id']}").is_success
    planned = {"day": "2026-12-02", "title": SECRET}
    assert client.put(f"/schedule/{uuid4()}", json=planned).is_success


def ids_of(settings: Settings, owner: int) -> Ids:
    """One of each thing an account has, by the name routes give it.

    What only AI finds is made for the first account alone, so the second gets
    an ID that names nothing.
    """
    engine = create_engine(sqlalchemy_url(settings.database_url))
    tables = Base.metadata.tables

    def first(table: str, column: str = "id", **wanted: str | int) -> str:
        query = select(tables[table].c[column])
        for name, value in wanted.items():
            query = query.where(tables[table].c[name] == value)
        found = connection.execute(query.order_by(tables[table].c[column])).first()
        return str(uuid4()) if found is None else str(found[0])

    with engine.connect() as connection:
        note = first("link", "from_id", owner_id=owner)
        type_id = first("note_type", owner_id=owner)
        space = first("space_member", "space_id", owner_id=owner)
        ids = {
            "note_id": note,
            "box_note_id": first("link", "to_id", owner_id=owner),
            "inbox_note_id": first("inbox_note", "note_id", owner_id=owner),
            "version_id": first("object_version", object_id=note),
            "passage_id": first("passage", object_id=note),
            "type_id": type_id,
            "field_id": first("field_definition", type_id=type_id),
            "tag_id": first("note_group", owner_id=owner, kind="tag"),
            "collection_id": first("note_group", owner_id=owner, kind="collection"),
            "space_id": space,
            "file_id": first("attached_file", owner_id=owner),
            "file_note_id": first("attached_file", "note_id", owner_id=owner),
        }
        for name, table in (
            ("image_id", "image"),
            ("link_id", "link"),
            ("event_id", "timeline_event"),
            ("entity_id", "entity"),
            ("mention_id", "mention"),
            ("suggestion_id", "suggestion"),
            ("connection_id", "connection"),
            ("contradiction_id", "contradiction"),
            ("view_id", "stated_view"),
            ("entry_id", "schedule_entry"),
        ):
            ids[name] = first(table, owner_id=owner)
        ids["other_entity_id"] = str(uuid4())
    engine.dispose()
    return ids


def send(client: TestClient, ids: Ids, route: tuple[str, str]) -> tuple[Response, str]:
    """The reply, and everything that was sent."""
    method, path = route
    if path.startswith("/inbox/"):
        ids = dict(ids, note_id=ids["inbox_note_id"])
    if path.endswith("/files"):
        ids = dict(ids, note_id=ids["file_note_id"])
    call = calls(ids)[route]
    group = ids["tag_id" if "/tags" in path else "collection_id"]
    names = dict(ids, group_id=group, day="2026-12-01", company="anthropic")
    url = f"{path.format(**names)}?{call.query}"
    if call.file is not None:
        return client.request(method, url, content=call.file), url
    return client.request(method, url, json=call.body), f"{url} {call.body}"


def readable(response: Response) -> str:
    if response.headers.get("content-type") != "application/zip":
        return response.text
    with ZipFile(io.BytesIO(response.content)) as archive:
        return "".join(
            name + archive.read(name).decode("latin-1") for name in archive.namelist()
        )


def badly_formed(response: Response) -> bool:
    """Refused for its shape, before any route could look at whose it is.

    A route's own 422 says why in words; the shape check lists the fields.
    """
    return response.status_code == 422 and isinstance(response.json()["detail"], list)


class Caller:
    """The second account, noting every reply that it should not have had."""

    def __init__(self, client: TestClient, theirs: Ids) -> None:
        self._client = client
        self._private = (SECRET, *theirs.values())
        self.wrong: list[str] = []
        # What the second account may have stored, by naming it in a change.
        self._stored: list[str] = []

    def call(self, ids: Ids, route: tuple[str, str]) -> None:
        response, sent = send(self._client, ids, route)
        if response.status_code >= 500:
            self.wrong.append(f"{route}: {response.status_code}")
        if badly_formed(response):
            self.wrong.append(f"{route}: badly formed, so nothing was checked")
        body = readable(response)
        if route[0] != "get":
            self._stored.append(sent)
        # An ID it sent, now or to be stored, is not news when it comes back.
        known = " ".join([sent, *self._stored])
        told = [x for x in self._private if x in body and x not in known]
        if told:
            self.wrong.append(f"{route}: {response.status_code} told {told}")


def protected_routes() -> set[tuple[str, str]]:
    # Not the hosted app, which keeps its description to itself.
    schema = create_app().openapi()
    return {
        (method, path)
        for path, methods in schema["paths"].items()
        for method in methods
        if path not in PUBLIC_PATHS
    }


def one_of_theirs(mine: Ids, theirs: Ids, route: tuple[str, str]) -> Iterator[Ids]:
    """My own IDs but for one, each in turn, that the route really sends."""
    for name, value in theirs.items():
        mixed = dict(mine, **{name: value})
        call = calls(mixed)[route]
        sent = f"{route[1]} {call.body} {call.query}"
        in_path = f"{{{name}}}" in route[1] or (
            "{group_id}" in route[1] and name in ("tag_id", "collection_id")
        )
        in_path |= name == "file_note_id" and route[1].endswith("/files")
        if in_path or value in sent:
            yield mixed


def test_host_16_no_route_gives_one_account_anothers_data(
    settings: Settings,
) -> None:
    app = create_app(settings)
    with (
        TestClient(app, cookies={COOKIE_NAME: MINE}) as me,
        TestClient(app, cookies={COOKIE_NAME: THEIRS}) as them,
    ):
        for holding in holdings():
            holding.write(me, settings)
        write_secrets(me, ids_of(settings, 1))
        private = ids_of(settings, 1)
        routes = protected_routes()
        # A new route has to be added to the calls.
        assert set(calls(private)) == routes
        reads = sorted(route for route in routes if route[0] == "get")
        changes = [route for route in calls(private) if route[0] != "get"]
        before = owner_rows(settings)
        caller = Caller(them, private)

        # With the other's IDs alone, while the second account has nothing.
        for route in [*reads, *changes, *reads]:
            caller.call(private, route)

        # Then with things of its own, and one of the other's IDs at a time:
        # in its own space, tag or link, say.
        for holding in holdings():
            if holding != graph.HOLDING:
                holding.write(them, settings)
        own = ids_of(settings, 2)
        for route in [*reads, *changes]:
            for mixed in one_of_theirs(own, private, route):
                caller.call(mixed, route)
        # Its own things, read back: nothing may have been tied to the other's.
        for route in reads:
            caller.call(own, route)

        assert caller.wrong == [], "\n".join(caller.wrong)
        after = owner_rows(settings)
        assert {name for name in before if before[name] != after[name]} == set()
