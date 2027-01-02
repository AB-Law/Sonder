"""Every route, called by one account with another account's IDs, for HOST-16."""

from collections.abc import Mapping
from dataclasses import dataclass
from uuid import uuid4

from pydantic import JsonValue

from tests.library.pdfs import pdf
from tests.library.writing import document, paragraph

# The first account's IDs, by the name a route gives them.
Ids = Mapping[str, str]


@dataclass(frozen=True)
class Call:
    body: JsonValue = None
    # The bytes of a file, for the routes that take one.
    file: bytes | None = None
    query: str = ""


def _new() -> str:
    return str(uuid4())


def _note(ids: Ids, note_id: str) -> JsonValue:
    """A note that points at a note, an image and a paragraph by these IDs."""
    link: JsonValue = {"type": "noteLink", "attrs": {"noteId": ids["note_id"]}}
    picture: JsonValue = {"type": "noteImage", "attrs": {"imageId": ids["image_id"]}}
    linking: JsonValue = {
        "type": "paragraph",
        "attrs": {"id": _new()},
        "content": [link],
    }
    body = document(paragraph("mine", ids["passage_id"]), picture, linking)
    return {"note_id": note_id, "version_id": _new(), "content": body}


def _version(ids: Ids) -> JsonValue:
    return {
        "version_id": _new(),
        "based_on_id": ids["version_id"],
        "content": document(paragraph("taken over")),
    }


def calls(ids: Ids) -> dict[tuple[str, str], Call]:
    """A route that is not here fails the test, so a new one has to be added."""
    note, space = ids["note_id"], ids["space_id"]
    december = "first=2026-12-01&last=2026-12-31"
    find: JsonValue = {"name": "o", "tag": ids["tag_id"], "type": ids["type_id"]}
    server: JsonValue = {
        "address": "http://db:5432",
        "message_type": "openai",
        "model": "m",
    }
    choice: JsonValue = {
        "latest_id": ids["version_id"],
        "other_id": ids["version_id"],
        "keep_id": ids["version_id"],
        "version_id": _new(),
    }
    return {
        ("get", "/auth/me"): Call(),
        ("get", "/account/deletion"): Call(),
        ("post", "/account/delete"): Call({"password": "not the password at all"}),
        ("get", "/preferences"): Call(),
        ("put", "/preferences"): Call({"theme": "dark", "time_zone": "UTC"}),
        ("get", "/notes"): Call(
            query=f"type={ids['type_id']}&collection={ids['collection_id']}"
        ),
        ("post", "/notes"): Call(_note(ids, ids["note_id"])),
        ("post", "/notes/find-by-name"): Call({"name": "o", "from_note_id": note}),
        ("get", "/notes/{note_id}"): Call(),
        ("delete", "/notes/{note_id}"): Call(),
        ("get", "/notes/{note_id}/versions"): Call(),
        ("post", "/notes/{note_id}/versions"): Call(_version(ids)),
        ("get", "/notes/{note_id}/versions/{version_id}"): Call(),
        ("post", "/notes/{note_id}/versions/{version_id}/restore"): Call(
            {"version_id": _new(), "based_on_id": ids["version_id"]}
        ),
        ("get", "/notes/{note_id}/conflict"): Call(),
        ("post", "/notes/{note_id}/conflict"): Call(choice),
        ("get", "/notes/{note_id}/privacy"): Call(),
        ("put", "/notes/{note_id}/privacy"): Call({"setting": "cloud_allowed"}),
        ("get", "/notes/{note_id}/properties"): Call(),
        ("patch", "/notes/{note_id}/properties"): Call(
            {"values": {ids["field_id"]: "5"}}
        ),
        ("put", "/notes/{note_id}/type"): Call({"type_id": ids["type_id"]}),
        ("get", "/note-types"): Call(),
        ("post", "/note-types"): Call({"type_id": ids["type_id"], "name": "Mine"}),
        ("post", "/note-types/{type_id}/fields"): Call(
            {"id": _new(), "name": "x", "kind": "text"}
        ),
        ("patch", "/note-types/{type_id}"): Call({"name": "Taken"}),
        ("delete", "/note-types/{type_id}"): Call(),
        ("post", "/notes/{note_id}/bin"): Call(),
        ("get", "/bin"): Call(),
        ("post", "/bin/{note_id}/restore"): Call(),
        ("delete", "/bin/{note_id}"): Call(),
        ("get", "/daily-pages"): Call(query="first=2026-01-01&last=2026-12-31"),
        ("put", "/daily-pages/today"): Call(),
        ("put", "/daily-pages/{day}"): Call(),
        ("get", "/daily-pages/previews"): Call(query=december),
        ("get", "/schedule"): Call(query=december),
        ("put", "/schedule/shown"): Call({"shown": True}),
        ("put", "/schedule/{entry_id}"): Call({"day": "2026-12-02", "title": "Taken"}),
        ("delete", "/schedule/{entry_id}"): Call(),
        ("get", "/tags"): Call(),
        ("post", "/tags"): Call({"id": ids["tag_id"], "name": "Mine"}),
        ("delete", "/tags/{group_id}"): Call(),
        ("get", "/tags/{group_id}/notes"): Call(),
        ("put", "/tags/{group_id}/notes/{note_id}"): Call(),
        ("delete", "/tags/{group_id}/notes/{note_id}"): Call(),
        ("get", "/notes/{note_id}/tags"): Call(),
        ("get", "/collections"): Call(),
        ("post", "/collections"): Call({"id": ids["collection_id"], "name": "Mine"}),
        ("delete", "/collections/{group_id}"): Call(),
        ("get", "/collections/{group_id}/notes"): Call(),
        ("put", "/collections/{group_id}/notes/{note_id}"): Call(),
        ("delete", "/collections/{group_id}/notes/{note_id}"): Call(),
        ("get", "/notes/{note_id}/collections"): Call(),
        ("get", "/inbox"): Call(),
        ("post", "/inbox"): Call(_note(ids, _new())),
        ("post", "/inbox/{note_id}/sort"): Call(
            {
                "type_id": ids["type_id"],
                "collection_id": ids["collection_id"],
                "label_ids": [ids["tag_id"]],
                "space_id": space,
            }
        ),
        ("post", "/links"): Call(
            {"link_id": _new(), "from_note_id": note, "to_note_id": note}
        ),
        ("patch", "/links/{link_id}"): Call({"kind": "causes"}),
        ("delete", "/links/{link_id}"): Call(),
        ("get", "/notes/{note_id}/links"): Call(),
        ("get", "/notes/{note_id}/backlinks"): Call(),
        ("get", "/notes/{note_id}/map"): Call(),
        ("put", "/notes/{note_id}/map/{box_note_id}"): Call({"x": 9, "y": 9}),
        ("get", "/notes/{note_id}/near"): Call(query=f"tag={ids['tag_id']}"),
        ("post", "/notes/{note_id}/near/find"): Call(find),
        ("post", "/search"): Call({"words": "note", "type_id": ids["type_id"]}),
        ("get", "/spaces"): Call(),
        ("get", "/space-summaries"): Call(),
        ("post", "/spaces"): Call({"id": space, "name": "Mine", "template": "blank"}),
        ("get", "/spaces/{space_id}"): Call(),
        ("delete", "/spaces/{space_id}"): Call(),
        ("put", "/spaces/{space_id}/name"): Call({"name": "Taken"}),
        ("put", "/spaces/{space_id}/description"): Call({"description": "Taken"}),
        ("put", "/spaces/{space_id}/switches"): Call({"status": False}),
        ("put", "/spaces/{space_id}/separate"): Call(),
        ("get", "/spaces/{space_id}/overview"): Call(),
        ("put", "/spaces/{space_id}/blocks"): Call(
            {"blocks": [{"note_type_id": ids["type_id"]}]}
        ),
        ("get", "/spaces/{space_id}/notes"): Call(),
        ("put", "/spaces/{space_id}/notes/{note_id}"): Call(query="move=true"),
        ("delete", "/spaces/{space_id}/notes/{note_id}"): Call(),
        ("get", "/notes/{note_id}/spaces"): Call(),
        ("put", "/spaces/{space_id}/notes/{note_id}/status"): Call(
            {"status": "discarded"}
        ),
        ("get", "/notes/{note_id}/statuses"): Call(),
        ("get", "/spaces/{space_id}/timeline"): Call(),
        ("put", "/spaces/{space_id}/timeline/{event_id}"): Call(
            {"name": "Taken", "date": "1912", "note_id": note}
        ),
        ("delete", "/spaces/{space_id}/timeline/{event_id}"): Call(),
        ("get", "/spaces/{space_id}/graph"): Call(),
        ("post", "/spaces/{space_id}/graph/find"): Call({"name": "o"}),
        ("get", "/notes/{note_id}/space-suggestion"): Call(),
        ("put", "/notes/{note_id}/space-suggestion/{space_id}/dismissed"): Call(),
        ("get", "/images/{image_id}"): Call(),
        ("put", "/notes/{note_id}/images/{image_id}"): Call(
            file=b"\x89PNG\r\n\x1a\nother"
        ),
        ("get", "/export/json"): Call(),
        ("get", "/export/markdown"): Call(),
        ("get", "/import/folder"): Call(),
        ("post", "/import/folder"): Call(file=b"not a zip", query="file_name=a.zip"),
        ("post", "/import/pdf"): Call(file=pdf("other"), query="file_name=a.pdf"),
        ("get", "/notes/{note_id}/files"): Call(),
        ("get", "/files/{file_id}"): Call(),
        ("get", "/ai/settings"): Call(),
        ("put", "/ai/settings"): Call({"company": "anthropic"}),
        ("put", "/ai/settings/where"): Call({"runs_on": "cloud"}),
        ("put", "/ai/settings/search-model"): Call({"search_model": ""}),
        ("get", "/ai/spending"): Call(),
        ("put", "/ai/spending/cap"): Call({"cap_microdollars": 1}),
        ("put", "/ai/keys/{company}"): Call({"key": "k" * 40}),
        ("delete", "/ai/keys/{company}"): Call(),
        # No key is saved, so no company is called.
        ("post", "/ai/keys/{company}/test"): Call(),
        ("get", "/ai/local"): Call(),
        ("put", "/ai/local"): Call(server),
        ("post", "/ai/local/models"): Call({"address": "http://db:5432"}),
        ("post", "/ai/local/test"): Call(server),
        ("get", "/ai/jobs"): Call(),
        ("post", "/ai/jobs/retry"): Call({"note_id": note, "task": "read_note"}),
        ("get", "/ai/rebuild"): Call(),
        ("post", "/ai/rebuild"): Call({"choice": "local"}),
        ("delete", "/ai/rebuild"): Call(),
        ("post", "/ai/rebuild/accept"): Call(),
        ("get", "/ai/rebuild/comparison"): Call(),
        ("post", "/ai/rebuild/go-on"): Call(),
        ("get", "/ai/rebuild/options"): Call(),
        ("get", "/ai/views"): Call(),
        ("put", "/ai/views"): Call({"on": True}),
        ("get", "/assistant/models"): Call(),
        ("post", "/assistant/ask"): Call(
            {"question": "What is noted?", "place": "local", "world_id": space}
        ),
        ("get", "/notes/{note_id}/found"): Call(),
        ("post", "/notes/{note_id}/found/links"): Call(
            {
                "to_note_id": note,
                "kind": "relates_to",
                "passage_id": ids["passage_id"],
            }
        ),
        ("post", "/notes/{note_id}/found/items"): Call(
            {
                "entity_id": ids["entity_id"],
                "kind": "person",
                "name": "Other",
                "places": [{"passage_id": ids["passage_id"], "quote": "Other"}],
            }
        ),
        ("delete", "/found/mentions/{mention_id}"): Call(),
        ("post", "/found/questions/{suggestion_id}/approve"): Call(),
        ("post", "/found/questions/{suggestion_id}/reject"): Call(),
        ("post", "/found/questions/{suggestion_id}/take-back"): Call(),
        ("get", "/review"): Call(),
        ("get", "/review/items"): Call(),
        ("post", "/review/items/{entity_id}/split"): Call(),
        ("post", "/review/merges"): Call(
            {"keep_id": ids["entity_id"], "other_id": ids["other_entity_id"]}
        ),
        ("post", "/review/questions/{suggestion_id}/approve-new-name"): Call(),
        ("post", "/review/questions/{suggestion_id}/approve-other-note"): Call(
            {"note_id": note}
        ),
        ("post", "/review/questions/{suggestion_id}/unpick"): Call(
            {"picked_id": ids["entity_id"]}
        ),
        ("get", "/connections"): Call(),
        ("put", "/connections/{connection_id}"): Call({"state": "rejected"}),
        ("post", "/contradictions/{contradiction_id}/dismissal"): Call(),
        ("delete", "/contradictions/{contradiction_id}/dismissal"): Call(),
        ("get", "/notes/{note_id}/contradictions"): Call(),
        ("get", "/notes/{note_id}/views"): Call(),
        ("post", "/views/{view_id}/rejection"): Call(),
        ("delete", "/views/{view_id}/rejection"): Call(),
        ("get", "/notes/{note_id}/related"): Call(),
        ("post", "/notes/{note_id}/related"): Call(
            {
                "to_note_id": note,
                "reason": "x",
                "here": {"passage_id": ids["passage_id"], "quote": "note"},
                "there": {"passage_id": ids["passage_id"], "quote": "note"},
            }
        ),
        ("get", "/graph/clusters"): Call(query=f"tag={ids['tag_id']}"),
        ("get", "/graph/clusters/{group_id}"): Call(),
        ("post", "/graph/clusters/find"): Call(find),
        ("post", "/graph/finds"): Call({"note_ids": [note]}),
        ("get", "/home"): Call(),
        ("get", "/home/connections"): Call(query="local_runs=false"),
        ("get", "/home/unfinished"): Call(),
    }
