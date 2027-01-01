"""Keyword search through the web API, on a real database."""

from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic import BaseModel, HttpUrl
from sqlalchemy import create_engine, text

from sonder.database.service import sqlalchemy_url
from sonder.settings import Settings
from tests.notes.builders import document
from tests.two_accounts import MINE, THEIRS, signed_in, two_signed_in_accounts

pytestmark = pytest.mark.integration


class Hit(BaseModel):
    note_id: UUID
    name: str
    paragraph_id: UUID
    snippet: str
    type_name: str | None
    edited_at: datetime


class Reply(BaseModel):
    notes: list[Hit]
    meaning: str


@pytest.fixture(scope="module")
def two_accounts() -> Iterator[Settings]:
    with two_signed_in_accounts() as settings:
        # An address nothing listens on: these tests are about words.
        yield settings.model_copy(update={"ollama_url": HttpUrl("http://127.0.0.1:9")})


@pytest.fixture
def client(two_accounts: Settings) -> Iterator[TestClient]:
    engine = create_engine(sqlalchemy_url(two_accounts.database_url))
    with engine.begin() as connection:
        connection.execute(text("TRUNCATE object, note_type CASCADE"))
    engine.dispose()
    yield from signed_in(two_accounts, MINE)


@pytest.fixture
def stranger(two_accounts: Settings) -> Iterator[TestClient]:
    yield from signed_in(two_accounts, THEIRS)


def write(client: TestClient, *paragraphs: str) -> UUID:
    note_id = uuid4()
    body = {
        "note_id": str(note_id),
        "version_id": str(uuid4()),
        "content": document(*((uuid4(), words) for words in paragraphs)),
    }
    assert client.post("/notes", json=body).status_code == 201
    return note_id


def search(client: TestClient, words: str, **filters: object) -> list[Hit]:
    reply = client.post("/search", json={"words": words, **filters})
    assert reply.status_code == 200
    return Reply.model_validate_json(reply.content).notes


def found(client: TestClient, words: str, **filters: object) -> list[UUID]:
    return [hit.note_id for hit in search(client, words, **filters)]


def test_srch_1_a_word_used_once_finds_its_note_first(client: TestClient) -> None:
    write(client, "Notes on the garden")
    wanted = write(client, "Trip plans", "We saw a pangolin at dusk")
    write(client, "More garden notes")

    hits = search(client, "PANGOLIN")

    assert [hit.note_id for hit in hits] == [wanted]
    assert hits[0].name == "Trip plans"
    assert hits[0].snippet == "We saw a pangolin at dusk"


def test_an_edited_note_is_found_by_its_new_words_only(client: TestClient) -> None:
    note_id = write(client, "the old lighthouse")
    first = client.get(f"/notes/{note_id}").json()["version"]
    client.post(
        f"/notes/{note_id}/versions",
        json={
            "version_id": str(uuid4()),
            "based_on_id": first["id"],
            "content": document((uuid4(), "a new harbour")),
        },
    )

    assert found(client, "harbour") == [note_id]
    assert found(client, "lighthouse") == []


@pytest.mark.parametrize(
    ("written", "searched"),
    [
        ("मेरी हिन्दी कहानी 🌱", "हिन्दी"),
        ("மழையில் ஒரு புத்தகம் 🌧️", "புத்தகம்"),
        ("A quiet café 👩‍👩‍👧", "café"),
        # Typed as one character, searched as a letter and an accent.
        ("क़िला and a crème brûlée", "cre\u0300me"),
    ],
)
def test_save_8_other_scripts_are_found_and_survive(
    client: TestClient, written: str, searched: str
) -> None:
    note_id = write(client, written)

    hits = search(client, searched)
    stored = client.get(f"/notes/{note_id}").json()["paragraphs"][0]["text"]

    assert [hit.note_id for hit in hits] == [note_id]
    assert hits[0].snippet == written
    assert stored == written


def test_part_of_a_hindi_word_is_not_a_match(client: TestClient) -> None:
    write(client, "हिन्दी कहानी")

    assert found(client, "कह") == []


def test_words_are_read_like_a_web_search(client: TestClient) -> None:
    both = write(client, "red kite over the hill")
    kite = write(client, "a kite that is blue")

    assert found(client, "red kite") == [both]
    assert found(client, '"kite over"') == [both]
    assert found(client, "kite -red") == [kite]
    assert found(client, "🌱 & | ! :*") == []


def test_words_in_different_paragraphs_find_the_note(client: TestClient) -> None:
    note_id = write(client, "Goa", "packing list", "the trip in May")

    hits = search(client, "goa trip")

    assert [hit.note_id for hit in hits] == [note_id]
    assert hits[0].snippet == "Goa"


def test_the_paragraph_with_most_of_the_words_is_shown(client: TestClient) -> None:
    write(client, "goa goa goa", "we booked the goa trip")

    assert search(client, "goa trip")[0].snippet == "we booked the goa trip"


def test_words_split_between_two_notes_find_neither(client: TestClient) -> None:
    write(client, "goa")
    write(client, "trip")

    assert found(client, "goa trip") == []


def test_a_left_out_word_anywhere_removes_the_note(client: TestClient) -> None:
    write(client, "goa", "rain all week")
    dry = write(client, "goa", "sunshine")

    assert found(client, "goa -rain") == [dry]


def test_a_phrase_has_to_be_in_one_paragraph(client: TestClient) -> None:
    write(client, "a red", "kite")

    assert found(client, '"red kite"') == []


def test_either_side_of_or_can_match(client: TestClient) -> None:
    goa = write(client, "goa", "trip")
    pune = write(client, "pune")

    assert set(found(client, "goa trip or pune")) == {goa, pune}
    assert found(client, "goa pune or 🌱") == []


def backdate(settings: Settings, note_id: UUID, when: datetime) -> None:
    """As if the note, and each version it has so far, had been written then."""
    engine = create_engine(sqlalchemy_url(settings.database_url))
    with engine.begin() as connection:
        values = {"id": note_id, "when": when}
        connection.execute(
            text("UPDATE object SET created_at = :when WHERE id = :id"), values
        )
        connection.execute(
            text("UPDATE object_version SET created_at = :when WHERE object_id = :id"),
            values,
        )
    engine.dispose()


def edit(client: TestClient, note_id: UUID, words: str) -> None:
    version = client.get(f"/notes/{note_id}").json()["version"]
    body = {
        "version_id": str(uuid4()),
        "based_on_id": version["id"],
        "content": document((uuid4(), words)),
    }
    assert client.post(f"/notes/{note_id}/versions", json=body).status_code == 200


def test_a_note_is_listed_once_with_the_most_matches_first(client: TestClient) -> None:
    less = write(client, "otter", "another otter")
    more = write(client, "otter otter otter")

    assert found(client, "otter") == [more, less]
    assert found(client, "otter", limit=1) == [more]


def test_results_can_be_filtered_by_type(client: TestClient) -> None:
    type_id = str(uuid4())
    client.post("/note-types", json={"type_id": type_id, "name": "Book"})
    book = write(client, "dune")
    plain = write(client, "dune walk")
    client.put(f"/notes/{book}/type", json={"type_id": type_id})

    assert found(client, "dune", type_id=type_id) == [book]
    types = {hit.note_id: hit.type_name for hit in search(client, "dune")}
    assert types == {book: "Book", plain: None}


def test_results_can_be_filtered_by_date(client: TestClient) -> None:
    note_id = write(client, "monsoon")

    assert found(client, "monsoon", edited_from="2000-01-01T00:00:00Z") == [note_id]
    assert found(client, "monsoon", edited_from="2999-01-01T00:00:00Z") == []
    assert found(client, "monsoon", edited_before="2000-01-01T00:00:00Z") == []


def test_the_date_is_of_the_last_edit_not_of_writing(
    client: TestClient, two_accounts: Settings
) -> None:
    now = datetime.now(UTC)
    last_month, week_ago = now - timedelta(days=40), now - timedelta(days=7)
    edited_today = write(client, "monsoon")
    left_alone = write(client, "monsoon")
    for note_id in (edited_today, left_alone):
        backdate(two_accounts, note_id, last_month)
    edit(client, edited_today, "monsoon again")

    since = week_ago.isoformat()
    assert found(client, "monsoon", edited_from=since) == [edited_today]
    assert found(client, "monsoon", edited_before=since) == [left_alone]
    first, second = search(client, "monsoon")
    assert (first.note_id, second.note_id) == (edited_today, left_alone)
    assert first.edited_at > week_ago
    assert second.edited_at == last_month


def test_another_account_finds_nothing(
    client: TestClient, stranger: TestClient
) -> None:
    write(client, "my secret marmalade")

    assert found(stranger, "marmalade") == []


def test_without_the_local_model_the_reply_says_so(client: TestClient) -> None:
    note_id = write(client, "monsoon")

    reply = client.post("/search", json={"words": "monsoon"}).json()

    assert reply["meaning"] == "unavailable"
    assert [(n["note_id"], n["matched_by"]) for n in reply["notes"]] == [
        (str(note_id), "words")
    ]


def test_a_very_long_paragraph_is_still_saved(client: TestClient) -> None:
    words = " ".join(f"w{number}" for number in range(200_000))
    note_id = write(client, f"findme {words}")

    assert found(client, "findme") == [note_id]


@pytest.mark.parametrize(
    "body",
    [
        {"words": "   "},
        {"words": "a" * 201},
        {"words": "a\u0000b"},
        {"words": "a", "limit": 500},
        {"words": "a", "edited_from": "2026-01-01T00:00:00"},
    ],
)
def test_a_bad_search_is_refused(client: TestClient, body: dict[str, object]) -> None:
    assert client.post("/search", json=body).status_code == 422


def test_the_start_of_a_word_finds_it(client: TestClient) -> None:
    walking = write(client, "Walking by the பெருங்கடல் today")
    art = write(client, "An artist")

    assert found(client, "walk") == [walking]
    assert found(client, "பெருங்") == [walking]
    # Too short to stand for a longer word, and quotes mean the whole word.
    assert found(client, "wa") == []
    assert found(client, '"walk"') == []
    # Leaving "art" out does not lose "artist".
    assert found(client, "artist -art") == [art]


def test_a_journal_page_is_named_by_its_day(client: TestClient) -> None:
    page = client.put("/daily-pages/2027-01-05").json()["note"]["version"]
    body = {
        "version_id": str(uuid4()),
        "based_on_id": page["id"],
        "content": document((uuid4(), "A heron on the wall")),
    }
    url = f"/notes/{page['note_id']}/versions"
    assert client.post(url, json=body).is_success

    (hit,) = search(client, "heron")
    assert hit.name == "Journal, 5 January 2027"
