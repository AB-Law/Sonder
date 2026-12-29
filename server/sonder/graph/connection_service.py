"""The connections of the "Me" page. See connections.md.

A connection is shown while both its quotes are in their paragraphs, both notes
are in real life and neither is "no AI". One not yet kept also goes once you link
the two yourself, or say they are not related.
"""

from collections.abc import Sequence
from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.graph import connection_repository, decisions
from sonder.graph.connection_leads import leads_of
from sonder.graph.connection_repository import withdraw
from sonder.graph.connection_schemas import (
    REASON_LENGTH,
    Choice,
    ConnectedNote,
    Connection,
    ConnectionNotFoundError,
    ConnectionState,
    Lead,
    NewConnection,
    Side,
)
from sonder.graph.connection_tables import ConnectionRow
from sonder.graph.schemas import Origin
from sonder.graph.tables import LinkRow
from sonder.notes.service import (
    MAIN_WORLD_ID,
    NoteReferences,
    ParagraphKey,
    PrivacyLevel,
    lock_note,
    strictest,
    worlds_of,
)

__all__ = [
    "REASON_LENGTH",
    "Choice",
    "ConnectedNote",
    "Connection",
    "ConnectionNotFoundError",
    "ConnectionState",
    "Connections",
    "Lead",
    "NewConnection",
    "Side",
    "withdraw",
]


class Connections:
    """Every method takes the owner, and sees that owner's notes only."""

    def __init__(self, database: Database) -> None:
        self._database = database
        self._notes = NoteReferences(database)

    async def listed(self, owner: AccountId) -> tuple[Connection, ...]:
        """Those suggested and those you kept, newest first."""
        async with self._database.transaction() as session:
            every = await connection_repository.all_of(session, owner)
            unwanted = await _linked_by_hand(session, owner)
            unwanted |= await _not_related(session, owner)
        # One you kept stays, whatever you did to the pair since.
        rows = [
            row
            for row in every
            if row.state == ConnectionState.KEPT
            or (
                row.state == ConnectionState.SUGGESTED
                and frozenset((row.first_note_id, row.second_note_id)) not in unwanted
            )
        ]
        holding = await self._holding(owner, rows)
        names = await self._notes.names(
            owner, {key[0] for row in rows for key in _keys(row)}
        )
        levels = await self._notes.paragraph_privacy(
            owner, {key for row in rows for key in _keys(row)}
        )
        worlds = await self._notes.worlds(owner, names.keys())
        real = {note for note, world in worlds.items() if world == MAIN_WORLD_ID}
        return tuple(
            _view(row, names, level)
            for row in rows
            if row.id in holding
            and {row.first_note_id, row.second_note_id} <= real
            and (
                level := strictest(
                    levels.get(k, PrivacyLevel.NO_AI) for k in _keys(row)
                )
            )
            is not PrivacyLevel.NO_AI
        )

    async def choose(self, owner: AccountId, connection_id: UUID, to: Choice) -> None:
        """Keep, reject, or take either back. Raises ConnectionNotFoundError."""
        async with self._database.transaction() as session:
            row = await session.scalar(
                select(ConnectionRow)
                .where(
                    ConnectionRow.owner_id == owner,
                    ConnectionRow.id == connection_id,
                    ConnectionRow.state != ConnectionState.NONE.value,
                )
                .with_for_update()
            )
            # A rejected one whose words were removed has nothing to show again.
            if row is None or (row.reason is None and to is not Choice.REJECTED):
                raise ConnectionNotFoundError(connection_id)
            row.state = to.value
            row.decided_at = None if to is Choice.SUGGESTED else datetime.now(UTC)

    async def leads(self, owner: AccountId, note_id: UUID) -> tuple[Lead, ...]:
        """The pairs with this note that are still worth asking about.

        Left out: what you linked, rejected or were already shown, and a "no"
        about the same two paragraphs.
        """
        async with self._database.transaction() as session:
            found = await leads_of(session, owner, note_id)
            before = await connection_repository.touching(session, owner, note_id)
            linked = await _linked_by_hand(session, owner)
            rejected = await decisions.rejected_links(session, owner, note_id)
        stale = await self._stale(owner, before)
        asked: dict[UUID, set[UUID] | None] = {}
        for row in before:
            if row.id in stale:
                continue
            other = _other(row, note_id)
            said_no = row.state == ConnectionState.NONE
            asked[other] = (
                {row.first_passage_id, row.second_passage_id} if said_no else None
            )
        return tuple(
            lead
            for lead in found
            if lead.there.note_id not in rejected
            and frozenset((note_id, lead.there.note_id)) not in linked
            and _worth_asking(asked, lead)
        )

    async def store_in(
        self,
        session: AsyncSession,
        owner: AccountId,
        note_id: UUID,
        found: Sequence[NewConnection],
    ) -> None:
        """Add AI's answers about one note, in the caller's transaction.

        A pair you answered meanwhile is left as it is. Suggestions whose words
        are gone are removed.
        """
        if not await lock_note(session, owner, note_id):
            return
        before = await connection_repository.touching(session, owner, note_id)
        stale = await self._stale(owner, before)
        await connection_repository.drop(session, owner, stale)
        rows = {
            _other(row, note_id): row
            for row in await connection_repository.touching(session, owner, note_id)
        }
        ends = {note_id, *(new.other.note_id for new in found)}
        worlds = await worlds_of(session, owner, ends)
        for new in found:
            other = new.other.note_id
            row = rows.get(other)
            # A move or a delete can happen while the model works.
            if worlds.get(other) != MAIN_WORLD_ID:
                continue
            if row is None:
                session.add(_row(owner, new))
            elif row.state == ConnectionState.NONE:
                _fill(row, new)

    async def _stale(
        self, owner: AccountId, rows: Sequence[ConnectionRow]
    ) -> frozenset[UUID]:
        """Unanswered suggestions whose quotes are no longer there."""
        suggested = [r for r in rows if r.state == ConnectionState.SUGGESTED]
        holding = await self._holding(owner, suggested)
        return frozenset(r.id for r in suggested if r.id not in holding)

    async def _holding(
        self, owner: AccountId, rows: Sequence[ConnectionRow]
    ) -> frozenset[UUID]:
        """The rows whose two quotes are both still in their paragraphs."""
        texts = await self._notes.paragraph_texts(
            owner, {key for row in rows for key in _keys(row)}
        )
        return frozenset(
            row.id
            for row in rows
            if all(
                quote and quote in texts.get(key, "")
                for key, quote in zip(
                    _keys(row), (row.first_quote, row.second_quote), strict=True
                )
            )
        )


async def _linked_by_hand(
    session: AsyncSession, owner: AccountId
) -> frozenset[frozenset[UUID]]:
    rows = await session.execute(
        select(LinkRow.from_id, LinkRow.to_id).where(
            LinkRow.owner_id == owner, LinkRow.origin == Origin.YOU.value
        )
    )
    return frozenset(frozenset((one, other)) for one, other in rows)


async def _not_related(
    session: AsyncSession, owner: AccountId
) -> frozenset[frozenset[UUID]]:
    """The pairs you said "Not related" about on a note."""
    rows = await decisions.all_of(session, owner)
    return frozenset(
        frozenset((row.note_id, row.other_note_id))
        for row in rows
        if row.other_note_id is not None
    )


def _worth_asking(asked: dict[UUID, set[UUID] | None], lead: Lead) -> bool:
    other = lead.there.note_id
    if other not in asked:
        return True
    passages = asked[other]
    return passages is not None and passages != {
        lead.here.passage_id,
        lead.there.passage_id,
    }


def _keys(row: ConnectionRow) -> tuple[ParagraphKey, ParagraphKey]:
    return (
        (row.first_note_id, row.first_passage_id),
        (row.second_note_id, row.second_passage_id),
    )


def _other(row: ConnectionRow, note_id: UUID) -> UUID:
    return row.second_note_id if row.first_note_id == note_id else row.first_note_id


def _view(
    row: ConnectionRow, names: dict[UUID, str], level: PrivacyLevel
) -> Connection:
    quotes = (row.first_quote, row.second_quote)
    return Connection(
        connection_id=row.id,
        state=ConnectionState(row.state),
        reason=row.reason or "",
        level=level,
        found_at=row.created_at,
        notes=tuple(
            ConnectedNote(
                note_id=note, name=names[note], passage_id=passage, quote=quote or ""
            )
            for (note, passage), quote in zip(_keys(row), quotes, strict=True)
        ),
    )


def _row(owner: AccountId, new: NewConnection) -> ConnectionRow:
    first, second = sorted((new.one, new.other), key=lambda side: side.note_id)
    row = ConnectionRow(
        id=uuid4(),
        owner_id=owner,
        first_note_id=first.note_id,
        second_note_id=second.note_id,
    )
    _fill(row, new)
    return row


def _fill(row: ConnectionRow, new: NewConnection) -> None:
    first, second = sorted((new.one, new.other), key=lambda side: side.note_id)
    said_yes = bool(new.reason)
    state = ConnectionState.SUGGESTED if said_yes else ConnectionState.NONE
    row.state = state.value
    row.reason = new.reason or None
    row.first_passage_id, row.second_passage_id = first.passage_id, second.passage_id
    row.first_quote = first.quote if said_yes else None
    row.second_quote = second.quote if said_yes else None
