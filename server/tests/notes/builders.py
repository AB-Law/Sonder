"""Example notes and changes for the tests."""

from collections.abc import Awaitable, Callable
from uuid import UUID, uuid4

from sonder.database.service import Database
from sonder.notes.service import Change, NewNote, Notes, Version

Work = Callable[[Notes, Database], Awaitable[None]]
Run = Callable[[Work], None]


def document(*paragraphs: tuple[UUID, str]) -> dict[str, object]:
    return {
        "type": "doc",
        "content": [
            {
                "type": "paragraph",
                "attrs": {"id": str(paragraph_id)},
                "content": [{"type": "text", "text": words}],
            }
            for paragraph_id, words in paragraphs
        ],
    }


def new_note(*paragraphs: tuple[UUID, str]) -> NewNote:
    return NewNote.model_validate(
        {"note_id": uuid4(), "version_id": uuid4(), "content": document(*paragraphs)}
    )


def change(based_on: Version, *paragraphs: tuple[UUID, str]) -> Change:
    return Change.model_validate(
        {
            "note_id": based_on.note_id,
            "version_id": uuid4(),
            "based_on_id": based_on.id,
            "content": document(*paragraphs),
        }
    )
