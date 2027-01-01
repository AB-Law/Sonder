"""What other modules may ask about a note they point at: its name and words.

A note's name is its first paragraph that has words.
"""

from collections.abc import Collection
from datetime import datetime
from uuid import UUID

from sqlalchemy import func, select, true, tuple_
from sqlalchemy.dialects.postgresql import distinct_on
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.notes import daily_repository, inbox_repository, privacy_levels
from sonder.notes.last_edit import last_edit
from sonder.notes.privacy_levels import ParagraphKey
from sonder.notes.privacy_schemas import PrivacyLevel
from sonder.notes.tables import ObjectRow, PassageRow
from sonder.notes.worlds import worlds_of

NAME_LENGTH = 200


class NoteReferences:
    """Looks up the owner's notes by ID. Another account's note is not there."""

    def __init__(self, database: Database) -> None:
        self._database = database

    async def names(
        self, owner: AccountId, note_ids: Collection[UUID]
    ) -> dict[UUID, str]:
        """The name of each note that exists. It is empty if nothing is written."""
        async with self._database.transaction() as session:
            found = await session.scalars(
                select(ObjectRow.id).where(
                    ObjectRow.owner_id == owner, ObjectRow.id.in_(note_ids)
                )
            )
            names = dict.fromkeys(found, "")
            names.update(await first_words(session, owner, note_ids))
        return names

    async def worlds(
        self, owner: AccountId, note_ids: Collection[UUID]
    ) -> dict[UUID, UUID]:
        """The world of each note that exists."""
        async with self._database.transaction() as session:
            return await worlds_of(session, owner, note_ids)

    async def edit_times(
        self, owner: AccountId, note_ids: Collection[UUID]
    ) -> dict[UUID, datetime]:
        """When each note was last edited: the time of its newest version."""
        edit = last_edit(ObjectRow.id)
        query = (
            select(ObjectRow.id, edit.c.edited_at)
            .join(edit, true())
            .where(ObjectRow.owner_id == owner, ObjectRow.id.in_(note_ids))
        )
        async with self._database.transaction() as session:
            rows = await session.execute(query)
            return {note_id: edited_at for note_id, edited_at in rows}

    async def journal_notes(
        self, owner: AccountId, note_ids: Collection[UUID]
    ) -> frozenset[UUID]:
        """Which of these notes are journal pages, and so private."""
        async with self._database.transaction() as session:
            return await daily_repository.journal_notes(
                session, owner, frozenset(note_ids)
            )

    async def journal_titles(
        self, owner: AccountId, note_ids: Collection[UUID]
    ) -> dict[UUID, str]:
        """What to call the journal pages among these, in lists: their date."""
        async with self._database.transaction() as session:
            days = await daily_repository.days_of(session, owner, frozenset(note_ids))
        return {
            note_id: f"Journal, {day.day} {day:%B %Y}" for note_id, day in days.items()
        }

    async def inbox_notes(
        self, owner: AccountId, note_ids: Collection[UUID]
    ) -> frozenset[UUID]:
        """Which of these notes are in the Inbox, and so private."""
        async with self._database.transaction() as session:
            return await inbox_repository.inbox_notes(
                session, owner, frozenset(note_ids)
            )

    async def privacy(
        self, owner: AccountId, note_ids: Collection[UUID]
    ) -> dict[UUID, PrivacyLevel]:
        """Who may read each note. A note left out must not be read at all."""
        async with self._database.transaction() as session:
            found = await privacy_levels.states(session, owner, note_ids)
        return {note_id: state.level for note_id, state in found.items()}

    async def paragraph_privacy(
        self, owner: AccountId, keys: Collection[ParagraphKey]
    ) -> dict[ParagraphKey, PrivacyLevel]:
        """Who may read each paragraph, counting what it links to."""
        async with self._database.transaction() as session:
            return await privacy_levels.paragraph_levels(session, owner, keys)

    async def paragraph_texts(
        self, owner: AccountId, keys: Collection[ParagraphKey]
    ) -> dict[ParagraphKey, str]:
        """The words of each paragraph that is still in its note."""
        query = (
            select(PassageRow.object_id, PassageRow.id, PassageRow.text)
            .join(ObjectRow, ObjectRow.id == PassageRow.object_id)
            .where(
                ObjectRow.owner_id == owner,
                tuple_(PassageRow.object_id, PassageRow.id).in_(keys),
                PassageRow.position.is_not(None),
            )
        )
        async with self._database.transaction() as session:
            rows = await session.execute(query)
            return {(note_id, key): text for note_id, key, text in rows}


async def first_words(
    session: AsyncSession, owner: AccountId, note_ids: Collection[UUID]
) -> dict[UUID, str]:
    """The name of each of the owner's notes that has words."""
    rows = await session.execute(
        select(PassageRow.object_id, PassageRow.text)
        .join(ObjectRow, ObjectRow.id == PassageRow.object_id)
        .where(
            ObjectRow.owner_id == owner,
            PassageRow.object_id.in_(note_ids),
            PassageRow.position.is_not(None),
            func.btrim(PassageRow.text, " \t\n") != "",
        )
        .ext(distinct_on(PassageRow.object_id))
        .order_by(PassageRow.object_id, PassageRow.position)
    )
    return {note_id: as_name(text) for note_id, text in rows}


def as_name(text: str) -> str:
    return " ".join(text.split())[:NAME_LENGTH]
