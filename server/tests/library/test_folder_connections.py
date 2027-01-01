"""IM-3: what connects the notes of an imported folder."""

import json
import re
from collections.abc import Iterator, Mapping

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from sonder.database.service import sqlalchemy_url
from sonder.library.folder_import_service import ImportReport, MissingKind
from sonder.settings import Settings
from tests.library.test_folder_import import report, upload, work, zipped
from tests.two_accounts import MINE, THEIRS, signed_in, two_signed_in_accounts

pytestmark = pytest.mark.integration

PNG = b"\x89PNG\r\n\x1a\n" + bytes(20)


@pytest.fixture(scope="module")
def settings() -> Iterator[Settings]:
    with two_signed_in_accounts() as made:
        yield made


@pytest.fixture(autouse=True)
def empty(settings: Settings) -> None:
    engine = create_engine(sqlalchemy_url(settings.database_url))
    with engine.begin() as connection:
        connection.execute(
            text(
                "TRUNCATE object, deleted_note, import_run, imported_file, "
                "note_group, note_type, procrastinate_jobs CASCADE"
            )
        )
    engine.dispose()


@pytest.fixture
def me(settings: Settings) -> Iterator[TestClient]:
    yield from signed_in(settings, MINE)


@pytest.fixture
def them(settings: Settings) -> Iterator[TestClient]:
    yield from signed_in(settings, THEIRS)


def brought_in(
    me: TestClient, settings: Settings, files: Mapping[str, str | bytes]
) -> ImportReport:
    assert upload(me, zipped(files)) == 202
    work(settings)
    return report(me)


def notes(client: TestClient) -> dict[str, str]:
    """Each note's ID by its name."""
    items = client.get("/notes").json()["notes"]
    return {item["name"]: item["id"] for item in items}


def words(client: TestClient, note_id: str) -> str:
    reply = client.get(f"/notes/{note_id}").json()
    return json.dumps(reply["version"]["content"])


def links(client: TestClient, note_id: str) -> list[tuple[str, str]]:
    """The kind and target of each link from a note."""
    reply = client.get(f"/notes/{note_id}/links")
    return [(item["link"]["kind"], item["link"]["to_note_id"]) for item in reply.json()]


def test_imp4_a_link_between_files_is_a_link_between_notes(
    me: TestClient, them: TestClient, settings: Settings
) -> None:
    done = brought_in(
        me,
        settings,
        {
            "notes/Walk.md": "# Walk\nSee [along the water](../places/The%20canal.md).",
            "places/The canal.md": "# The canal\nBack to [Walk](../notes/Walk.md).",
        },
    )

    ids = notes(me)
    walk, canal = ids["Walk"], ids["The canal"]
    assert links(me, walk) == [("relates_to", canal)]
    assert links(me, canal) == [("relates_to", walk)]
    assert "noteLink" in words(me, walk)
    # Words that only named the note give way to the link; others stay.
    assert "along the water (" in words(me, walk)
    assert "Back to [" not in words(me, canal)
    assert done.missing == ()
    assert them.get(f"/notes/{walk}/links").status_code == 404


def test_imp5_a_link_to_a_missing_file_stays_as_words_and_is_reported(
    me: TestClient, settings: Settings
) -> None:
    done = brought_in(
        me,
        settings,
        {"Walk.md": "# Walk\n[the old map](old-map.md) ![](cover.png)"},
    )

    walk = notes(me)["Walk"]
    assert "the old map (old-map.md)" in words(me, walk)
    assert links(me, walk) == []
    assert done.missing_total == 2
    assert {(found.kind, found.what, found.name) for found in done.missing} == {
        (MissingKind.LINK, "old-map.md", "Walk"),
        (MissingKind.PICTURE, "cover.png", "Walk"),
    }


def test_a_picture_comes_with_each_note_that_shows_it(
    me: TestClient, them: TestClient, settings: Settings
) -> None:
    done = brought_in(
        me,
        settings,
        {
            "a/One.md": "# One\n![A lock](../pictures/lock.png)",
            "a/Two.md": "# Two\n![Again](/pictures/lock.png) ![No](bad.png)",
            "a/bad.png": "not a picture",
            "pictures/lock.png": PNG,
        },
    )

    ids = notes(me)
    shown = re.search(r'"imageId": "([0-9a-f-]+)"', words(me, ids["One"]))
    assert shown is not None
    image = shown[1]
    assert image in words(me, ids["Two"])
    assert me.get(f"/images/{image}").content == PNG
    assert them.get(f"/images/{image}").status_code == 404
    assert [(found.kind, found.what) for found in done.missing] == [
        (MissingKind.PICTURE_UNUSABLE, "bad.png")
    ]


def test_tags_collections_types_and_fields_come_too(
    me: TestClient, them: TestClient, settings: Settings
) -> None:
    def book(name: str, pages: str) -> str:
        return (
            f"---\ntags: [River, river]\ncollections: [Shelf]\ntype: Book\n"
            f'fields:\n  Author: Ann\n  Pages: {pages}\n  Read: "2024-03-04"\n---\n'
            f"# {name}\n"
        )

    done = brought_in(
        me, settings, {"A.md": book("A", "12"), "B.md": book("B", "many")}
    )

    a = notes(me)["A"]
    [kind] = me.get("/note-types").json()
    assert kind["name"] == "Book"
    assert {field["name"]: field["kind"] for field in kind["fields"]} == {
        "Author": "text",
        # One file has words here, so both keep theirs.
        "Pages": "text",
        "Read": "date",
    }
    properties = me.get(f"/notes/{a}/properties").json()
    assert properties["type_id"] == kind["id"]
    assert sorted(properties["values"].values()) == ["12", "2024-03-04", "Ann"]
    assert [tag["name"] for tag in me.get(f"/notes/{a}/tags").json()] == ["River"]
    assert len(me.get(f"/notes/{a}/collections").json()) == 1
    assert done.missing == ()
    assert them.get("/note-types").json() == []
    assert them.get("/tags").json() == []


def test_a_field_with_no_type_stays_as_words(
    me: TestClient, settings: Settings
) -> None:
    brought_in(me, settings, {"A.md": "---\nfields:\n  Author: Ann\n---\n# A\n"})

    assert "Author: Ann" in words(me, notes(me)["A"])


def test_an_export_brings_its_listed_links_back(
    me: TestClient, settings: Settings
) -> None:
    first = "11111111-1111-4111-8111-111111111111"
    second = "22222222-2222-4222-8222-222222222222"
    brought_in(
        me,
        settings,
        {
            "notes/Cause.md": f"---\nid: {first}\n---\n# Cause\n\n## Links\n\n"
            "- Causes: [Effect](Effect.md)\n- Part of: [Effect](Effect.md) "
            "(found by AI)\n",
            "notes/Effect.md": f"---\nid: {second}\n---\n# Effect\n",
        },
    )

    assert links(me, first) == [("causes", second)]


def test_obsidian_wiki_links_embeds_and_tags_come_too(
    me: TestClient, settings: Settings
) -> None:
    done = brought_in(
        me,
        settings,
        {
            "Walk.md": "# Walk\nAlong [[the canal]] and [[Places/The Canal|water]] "
            "with ![[lock.png|300]] #river, see [[Nowhere]].\n\n"
            "`#code` [a #link](https://example.com/#top) #12",
            "Places/The canal.md": "# The canal\n[[walk#Start]] #River",
            "attachments/lock.png": PNG,
        },
    )

    ids = notes(me)
    walk, canal = ids["Walk"], ids["The canal"]
    assert links(me, walk) == [("relates_to", canal)]
    assert links(me, canal) == [("relates_to", walk)]
    written = words(me, walk)
    assert "noteImage" in written
    assert "water (" in written
    assert "[[Nowhere]]" in written
    assert "#river" in written
    assert [tag["name"].casefold() for tag in me.get(f"/notes/{walk}/tags").json()] == [
        "river"
    ]
    assert len(me.get(f"/notes/{canal}/tags").json()) == 1
    assert [(found.kind, found.what) for found in done.missing] == [
        (MissingKind.LINK, "Nowhere")
    ]


def test_an_export_keeps_its_brackets_and_signs_as_words(
    me: TestClient, settings: Settings
) -> None:
    one = "33333333-3333-4333-8333-333333333333"
    brought_in(
        me,
        settings,
        {"notes/A.md": f"---\nid: {one}\n---\n# A\n\n\\[\\[A\\]\\] #typed\n"},
    )

    assert "[[A]] #typed" in words(me, one)
    assert me.get(f"/notes/{one}/tags").json() == []
