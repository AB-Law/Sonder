"""The "Found in this note" endpoints."""

import asyncio
from collections.abc import Iterator
from dataclasses import dataclass
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient

from sonder.accounts.service import AccountId
from sonder.api.found import NoteFound
from sonder.database.service import Database
from sonder.graph.service import (
    Findings,
    FoundKind,
    NewAiLink,
    NewMention,
    NoteFindings,
)
from sonder.settings import Settings
from tests.library.writing import document, new_note, paragraph
from tests.two_accounts import MINE, THEIRS, signed_in, two_signed_in_accounts

pytestmark = pytest.mark.integration

SAID = "Ada Okafor saw the Old survey map."
PERSON = "Ada Okafor"
TARGET = "Old survey map"


@pytest.fixture(scope="module")
def two_accounts() -> Iterator[Settings]:
    with two_signed_in_accounts() as settings:
        yield settings


@pytest.fixture
def client(two_accounts: Settings) -> Iterator[TestClient]:
    yield from signed_in(two_accounts, MINE)


@pytest.fixture
def stranger(two_accounts: Settings) -> Iterator[TestClient]:
    yield from signed_in(two_accounts, THEIRS)


@dataclass(frozen=True)
class Read:
    """A note AI has read: it found a person in it, and linked it to a map."""

    note: str
    target: str
    paragraph: str
    settings: Settings

    def store(self) -> None:
        passage = UUID(self.paragraph)
        found = NoteFindings(
            note_id=UUID(self.note),
            mentions=(
                NewMention(
                    kind=FoundKind.PERSON, name=PERSON, passage_id=passage, quote=SAID
                ),
            ),
            links=(
                NewAiLink(to_note_id=UUID(self.target), passage_id=passage, quote=SAID),
            ),
        )

        async def main() -> None:
            database = Database(self.settings.database_url)
            await Findings(database).store(AccountId(1), found)
            await database.close()

        asyncio.run(main())


@pytest.fixture
def read(client: TestClient, two_accounts: Settings) -> Read:
    said = str(uuid4())
    note = new_note(client, paragraph(SAID, said))
    target = new_note(client, paragraph(TARGET))
    made = Read(note, target, said, two_accounts)
    made.store()
    return made


def _found(client: TestClient, note: str) -> NoteFound:
    reply = client.get(f"/notes/{note}/found")
    assert reply.status_code == 200
    return NoteFound.model_validate(reply.json())


def _save(client: TestClient, note: str, said: str, words: str) -> None:
    latest = client.get(f"/notes/{note}").json()
    body = {
        "version_id": str(uuid4()),
        "based_on_id": latest["version"]["id"],
        "content": document(paragraph(words, said)),
    }
    assert client.post(f"/notes/{note}/versions", json=body).is_success


def test_it_lists_links_and_items_with_their_sentences(
    client: TestClient, read: Read
) -> None:
    found = _found(client, read.note)

    (link,) = found.links
    assert (link.name, link.quote) == (TARGET, SAID)
    (item,) = found.items
    assert (item.kind, item.name) == ("person", PERSON)


def test_a_removed_link_stays_removed_after_an_edit_and_a_new_read(
    client: TestClient, read: Read
) -> None:
    (link,) = _found(client, read.note).links
    assert client.delete(f"/links/{link.link_id}").status_code == 204

    _save(client, read.note, read.paragraph, f"{SAID} Then she left.")
    read.store()

    assert not _found(client, read.note).links


def test_a_rejected_item_stays_rejected_after_an_edit_and_a_new_read(
    client: TestClient, read: Read
) -> None:
    (item,) = _found(client, read.note).items
    mention = item.places[0].mention_id
    assert client.delete(f"/found/mentions/{mention}").status_code == 204

    _save(client, read.note, read.paragraph, f"{SAID} Then she left.")
    read.store()

    assert not _found(client, read.note).items


def test_a_no_can_be_taken_back(client: TestClient, read: Read) -> None:
    before = _found(client, read.note)
    (link,), (item,) = before.links, before.items
    client.delete(f"/links/{link.link_id}")
    client.delete(f"/found/mentions/{item.places[0].mention_id}")

    base = f"/notes/{read.note}/found"
    assert (
        client.post(f"{base}/links", json=link.model_dump(mode="json")).status_code
        == 204
    )
    assert (
        client.post(f"{base}/items", json=item.model_dump(mode="json")).status_code
        == 204
    )

    after = _found(client, read.note)
    assert [x.name for x in after.links] == [TARGET]
    assert [x.name for x in after.items] == [PERSON]


def test_only_what_was_rejected_can_be_put_back(client: TestClient, read: Read) -> None:
    (item,) = _found(client, read.note).items

    reply = client.post(
        f"/notes/{read.note}/found/items", json=item.model_dump(mode="json")
    )

    assert reply.status_code == 404


def test_an_item_with_a_linked_note_of_its_name_is_not_offered_again(
    client: TestClient, read: Read
) -> None:
    person = new_note(client, paragraph(PERSON))
    link = {"link_id": str(uuid4()), "from_note_id": read.note, "to_note_id": person}
    assert client.post("/links", json=link).is_success

    assert not _found(client, read.note).items


def test_an_item_named_like_the_note_itself_is_not_offered(
    client: TestClient, two_accounts: Settings
) -> None:
    said = str(uuid4())
    # The note's first line is its name, and here it is the person's too.
    note = new_note(client, paragraph(PERSON), paragraph(SAID, said))
    target = new_note(client, paragraph(TARGET))
    Read(note, target, said, two_accounts).store()

    assert _found(client, note).items == ()


def test_a_renamed_ai_link_is_yours_and_leaves_the_text(
    client: TestClient, read: Read
) -> None:
    (link,) = _found(client, read.note).links

    reply = client.patch(f"/links/{link.link_id}", json={"kind": "causes"})

    assert (reply.json()["origin"], reply.json()["passage_id"]) == ("you", None)


def test_another_account_can_neither_see_nor_answer(
    client: TestClient, stranger: TestClient, read: Read
) -> None:
    found = _found(client, read.note)
    (link,), (item,) = found.links, found.items
    mention = item.places[0].mention_id
    base = f"/notes/{read.note}/found"

    assert stranger.get(base).status_code == 404
    assert stranger.delete(f"/found/mentions/{mention}").status_code == 404
    assert (
        stranger.post(f"{base}/links", json=link.model_dump(mode="json")).status_code
        == 404
    )
    assert (
        stranger.post(f"{base}/items", json=item.model_dump(mode="json")).status_code
        == 404
    )
    assert _found(client, read.note) == found


def test_a_note_marked_no_ai_says_so(client: TestClient) -> None:
    note = new_note(client, paragraph("Private."))
    client.put(f"/notes/{note}/privacy", json={"setting": "no_ai"})

    assert client.get(f"/notes/{note}/found").json()["state"] == "no_ai"
