"""Puts a title above a captured thought, as a new version of its note."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.notes import repository
from sonder.notes.inbox_schemas import Title
from sonder.notes.paragraphs import paragraphs_in
from sonder.notes.schemas import Change, Content, InvalidContentError, NoteNotFoundError
from sonder.notes.versions import add_version, announce, new_row


def titled(content: Content, title: Title) -> Content:
    """The same document with a heading first. Nothing else changes."""
    blocks = content.get("content", [])
    if not isinstance(blocks, list):
        raise InvalidContentError("This is not an editor document.")
    heading: Content = {
        "type": "heading",
        "attrs": {"id": str(title.paragraph_id), "level": 1},
        "content": [{"type": "text", "text": title.words}],
    }
    return {**content, "content": [heading, *blocks]}


async def add_title(
    session: AsyncSession, owner: AccountId, note_id: UUID, title: Title
) -> None:
    """The caller holds the note's lock. The words before are kept in history."""
    latest = await repository.latest_version(session, owner, note_id)
    if latest is None:
        raise NoteNotFoundError(note_id)
    change = Change(
        note_id=note_id,
        version_id=title.version_id,
        based_on_id=latest.id,
        content=titled(latest.content, title),
    )
    paragraphs = paragraphs_in(change.content)
    row = new_row(change, number=latest.number + 1, based_on_id=latest.id)
    await add_version(session, row)
    await repository.update_passages(session, owner, row, paragraphs)
    await announce(session, owner, row)
