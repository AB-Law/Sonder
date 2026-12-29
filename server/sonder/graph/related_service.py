"""Related notes: AI links that say why, with words from each note.

Read either way round. A link is shown only while both quotes are still in their
paragraphs. Removing one with `Links.remove` rejects the pair for good.
"""

from collections.abc import Sequence
from uuid import UUID, uuid4

from sqlalchemy import delete, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.graph import decisions, found_repository
from sonder.graph.related_schemas import (
    REASON_LENGTH,
    Compared,
    NewRelated,
    Quoted,
    RelatedNote,
)
from sonder.graph.schemas import LinkKind, Origin, ReviewState
from sonder.graph.suggestion_tables import SuggestionRow
from sonder.graph.tables import LinkRow
from sonder.notes.service import (
    NoteReferences,
    PrivacyLevel,
    lock_note,
    strictest,
    worlds_of,
)

__all__ = [
    "REASON_LENGTH",
    "Compared",
    "NewRelated",
    "Quoted",
    "RelatedNote",
    "RelatedNotes",
]


class RelatedNotes:
    """Every method takes the owner, and sees that owner's notes only."""

    def __init__(self, database: Database) -> None:
        self._database = database
        self._notes = NoteReferences(database)

    async def of_note(self, owner: AccountId, note_id: UUID) -> tuple[RelatedNote, ...]:
        """Oldest first. Empty for a note that is not the owner's."""
        rows = await self._related(owner, note_id)
        holding = await self._holding(owner, rows)
        pairs = [_from(row, note_id) for row in rows if row.id in holding]
        names = await self._notes.names(owner, {other for _, other, _, _ in pairs})
        keys = {(note_id, here.passage_id) for _, _, here, _ in pairs}
        keys |= {(other, there.passage_id) for _, other, _, there in pairs}
        levels = await self._notes.paragraph_privacy(owner, keys)
        return tuple(
            RelatedNote(
                link_id=row.id,
                note_id=other,
                name=names[other],
                reason=row.reason or "",
                here=here,
                there=there,
                level=strictest(
                    levels.get(key, PrivacyLevel.NO_AI)
                    for key in ((note_id, here.passage_id), (other, there.passage_id))
                ),
            )
            for row, other, here, there in pairs
            if other in names
        )

    async def compared(self, owner: AccountId, note_id: UUID) -> Compared:
        """What need not be compared with this note again."""
        async with self._database.transaction() as session:
            links = await found_repository.links_touching(session, owner, note_id)
            rejected = await decisions.rejected_links(session, owner, note_id)
            asked = await _asked_about(session, owner, note_id)
        related = [row for row in links if row.reason is not None]
        holding = await self._holding(owner, related)
        stale = frozenset(row.id for row in related if row.id not in holding)
        linked = {
            end
            for row in links
            if row.id not in stale
            for end in (row.from_id, row.to_id)
        }
        return Compared(
            known=frozenset((linked | rejected | asked) - {note_id}), stale=stale
        )

    async def store_in(
        self,
        session: AsyncSession,
        owner: AccountId,
        note_id: UUID,
        found: Sequence[NewRelated],
        stale: frozenset[UUID],
    ) -> None:
        """Remove the stale links and add the new ones, in the caller's transaction.

        A pair that has been linked or rejected meanwhile is left as it is.
        """
        if not await lock_note(session, owner, note_id):
            return
        await session.execute(
            delete(LinkRow).where(LinkRow.owner_id == owner, LinkRow.id.in_(stale))
        )
        links = await found_repository.links_touching(session, owner, note_id)
        taken = {end for row in links for end in (row.from_id, row.to_id)}
        taken |= await decisions.rejected_links(session, owner, note_id)
        ends = {note_id, *(new.to_note_id for new in found)}
        worlds = await worlds_of(session, owner, ends)
        for new in found:
            other = new.to_note_id
            # The database refuses two worlds too. A move can happen meanwhile.
            if other in taken or worlds.get(other) != worlds[note_id]:
                continue
            taken.add(other)
            session.add(_row(owner, note_id, new))

    async def _related(self, owner: AccountId, note_id: UUID) -> list[LinkRow]:
        async with self._database.transaction() as session:
            links = await found_repository.links_touching(session, owner, note_id)
        return [row for row in links if row.reason is not None]

    async def _holding(
        self, owner: AccountId, rows: Sequence[LinkRow]
    ) -> frozenset[UUID]:
        """The links whose two quotes are both still in their paragraphs."""
        quoted = {
            row.id: [
                (row.from_id, row.passage_id, row.quote),
                (row.to_id, row.to_passage_id, row.to_quote),
            ]
            for row in rows
        }
        keys = {
            (note, passage)
            for ends in quoted.values()
            for note, passage, _ in ends
            if passage
        }
        texts = await self._notes.paragraph_texts(owner, keys)
        return frozenset(
            link_id
            for link_id, ends in quoted.items()
            if all(
                passage and quote and quote in texts.get((note, passage), "")
                for note, passage, quote in ends
            )
        )


async def _asked_about(
    session: AsyncSession, owner: AccountId, note_id: UUID
) -> set[UUID]:
    """Notes with an "Is this your note?" to or from this one, however answered.

    A yes makes a link of its own, so a related one would be a second.
    """
    rows = await session.execute(
        select(SuggestionRow.note_id, SuggestionRow.target_note_id).where(
            SuggestionRow.owner_id == owner,
            SuggestionRow.target_note_id.is_not(None),
            or_(
                SuggestionRow.note_id == note_id,
                SuggestionRow.target_note_id == note_id,
            ),
        )
    )
    return {end for one, other in rows for end in (one, other) if end is not None}


def _from(row: LinkRow, note_id: UUID) -> tuple[LinkRow, UUID, Quoted, Quoted]:
    """The other note, the quote from this one, and the quote from the other."""
    # A row with a reason has all of these: the database checks it.
    ours = Quoted.model_validate({"passage_id": row.passage_id, "quote": row.quote})
    theirs = Quoted.model_validate(
        {"passage_id": row.to_passage_id, "quote": row.to_quote}
    )
    if row.from_id == note_id:
        return row, row.to_id, ours, theirs
    return row, row.from_id, theirs, ours


def _row(owner: AccountId, note_id: UUID, new: NewRelated) -> LinkRow:
    return LinkRow(
        id=uuid4(),
        owner_id=owner,
        from_id=note_id,
        to_id=new.to_note_id,
        passage_id=new.here.passage_id,
        quote=new.here.quote,
        to_passage_id=new.there.passage_id,
        to_quote=new.there.quote,
        reason=new.reason,
        kind=LinkKind.RELATES_TO.value,
        origin=Origin.AI.value,
        review_state=ReviewState.ACCEPTED.value,
    )
