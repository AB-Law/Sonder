"""Which of the owner's notes are of a type, have a tag or are named so.

For narrowing a graph. IDs are text, as the graph's walk holds them.
"""

from typing import Literal
from uuid import UUID

from sqlalchemy import ColumnElement, String, cast, exists, select
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.notes.daily_tables import DailyPageRow
from sonder.notes.group_schemas import GroupKind
from sonder.notes.inbox_tables import InboxNoteRow
from sonder.notes.list_repository import in_group, named
from sonder.notes.tables import ObjectRow

# A type's ID, or a journal page, an Inbox thought or a note with no type.
KindWanted = UUID | Literal["journal", "inbox", "note"]


async def notes_of(
    session: AsyncSession,
    owner: AccountId,
    kind: KindWanted | None,
    tag: UUID | None,
) -> frozenset[str]:
    """The notes of this kind that have this tag. None asks for any."""
    wanted: list[ColumnElement[bool]] = []
    if kind is not None:
        wanted.extend(_of_kind(owner, kind))
    if tag is not None:
        wanted.append(in_group(owner, GroupKind.TAG, tag))
    return await _ids(session, owner, wanted)


async def notes_named(
    session: AsyncSession, owner: AccountId, words: str
) -> frozenset[str]:
    """The notes whose name holds these letters, ignoring capitals."""
    return await _ids(session, owner, [named(words)])


async def _ids(
    session: AsyncSession, owner: AccountId, wanted: list[ColumnElement[bool]]
) -> frozenset[str]:
    query = select(cast(ObjectRow.id, String)).where(
        ObjectRow.owner_id == owner, *wanted
    )
    return frozenset(await session.scalars(query))


def _of_kind(owner: AccountId, kind: KindWanted) -> list[ColumnElement[bool]]:
    """A journal page or Inbox thought is that, whatever type it has."""
    journal = exists(
        select(DailyPageRow.note_id).where(
            DailyPageRow.owner_id == owner, DailyPageRow.note_id == ObjectRow.id
        )
    )
    inbox = exists(
        select(InboxNoteRow.note_id).where(
            InboxNoteRow.owner_id == owner, InboxNoteRow.note_id == ObjectRow.id
        )
    )
    match kind:
        case "journal":
            return [journal]
        case "inbox":
            return [inbox, ~journal]
        case "note":
            return [ObjectRow.type_id.is_(None), ~journal, ~inbox]
        case _:
            return [ObjectRow.type_id == kind, ~journal, ~inbox]
