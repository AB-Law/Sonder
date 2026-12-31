"""Possible contradictions between canon notes. See contradictions.md."""

from collections.abc import Collection, Sequence
from uuid import UUID, uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.graph import contradiction_repository
from sonder.graph.contradiction_repository import withdraw
from sonder.graph.contradiction_schemas import (
    REASON_LENGTH,
    Contradiction,
    ContradictionNotFoundError,
    ContradictionState,
    Line,
    NewContradiction,
)
from sonder.graph.contradiction_tables import ContradictionRow
from sonder.graph.found_rules import name_key
from sonder.notes.service import (
    NoteReferences,
    ParagraphKey,
    PrivacyLevel,
    lock_note,
    strictest,
)

__all__ = [
    "REASON_LENGTH",
    "Contradiction",
    "ContradictionNotFoundError",
    "Contradictions",
    "Line",
    "NewContradiction",
    "withdraw",
]


class Contradictions:
    """Every method takes the owner, and sees that owner's notes only."""

    def __init__(self, database: Database) -> None:
        self._database = database
        self._notes = NoteReferences(database)

    async def of_note(
        self, owner: AccountId, note_id: UUID, canon_beside: Collection[UUID]
    ) -> tuple[Contradiction, ...]:
        """The open ones, seen from this note, oldest first.

        `canon_beside` are the notes that are canon together with this one now.
        One is left out unless both quotes are still there and AI may read both.
        """
        async with self._database.transaction() as session:
            rows = await contradiction_repository.touching(session, owner, note_id)
        sides = [
            (row, here, there)
            for row in rows
            if row.state == ContradictionState.OPEN
            for here, there in [_sides(row, note_id)]
            if there.note_id in canon_beside
        ]
        keys = {_key(line) for _, here, there in sides for line in (here, there)}
        levels = await self._notes.paragraph_privacy(owner, keys)
        texts = await self._notes.paragraph_texts(owner, keys)

        def level(line: Line) -> PrivacyLevel:
            return levels.get(_key(line), PrivacyLevel.NO_AI)

        def readable(line: Line) -> bool:
            there = line.quote in texts.get(_key(line), "")
            return there and level(line) is not PrivacyLevel.NO_AI

        return tuple(
            Contradiction(
                contradiction_id=row.id,
                reason=row.reason,
                here=here,
                there=there,
                level=strictest((level(here), level(there))),
            )
            for row, here, there in sides
            if readable(here) and readable(there)
        )

    async def store_in(
        self,
        session: AsyncSession,
        owner: AccountId,
        note_id: UUID,
        asked: Collection[frozenset[ParagraphKey]],
        found: Sequence[NewContradiction],
    ) -> None:
        """Replace what is known of the pairs that were `asked` about, in the
        caller's transaction. One you dismissed is not stored again.
        """
        if not await lock_note(session, owner, note_id):
            return
        rows = await contradiction_repository.touching(session, owner, note_id)
        dismissed = [r for r in rows if r.state == ContradictionState.DISMISSED]
        # One found before keeps its ID, so a screen can still dismiss it.
        before = {_pair(r): r for r in rows if r.state == ContradictionState.OPEN}
        for new in found:
            pair = frozenset((_key(new.here), _key(new.there)))
            if any(_same(row, new) for row in dismissed):
                continue
            if not await lock_note(session, owner, new.there.note_id):
                continue
            if row := before.pop(pair, None):
                _write(row, new)
            else:
                session.add(_write(_row(owner), new))
        for pair, row in before.items():
            if pair in asked:
                await session.delete(row)

    async def dismiss(self, owner: AccountId, contradiction_id: UUID) -> None:
        """ "Not a contradiction". Raises ContradictionNotFoundError."""
        async with self._database.transaction() as session:
            row = await self._row(session, owner, contradiction_id)
            row.state = ContradictionState.DISMISSED.value

    async def take_back(self, owner: AccountId, contradiction_id: UUID) -> None:
        """Undo a dismissal. Raises ContradictionNotFoundError."""
        async with self._database.transaction() as session:
            row = await self._row(session, owner, contradiction_id)
            if row.quote is None or row.other_quote is None:
                raise ContradictionNotFoundError(contradiction_id)
            row.state = ContradictionState.OPEN.value

    async def _row(
        self, session: AsyncSession, owner: AccountId, contradiction_id: UUID
    ) -> ContradictionRow:
        row = await session.get(
            ContradictionRow, contradiction_id, with_for_update=True
        )
        if row is None or row.owner_id != owner:
            raise ContradictionNotFoundError(contradiction_id)
        return row


def _key(line: Line) -> ParagraphKey:
    return (line.note_id, line.passage_id)


def _pair(row: ContradictionRow) -> frozenset[ParagraphKey]:
    """The two paragraphs, whichever note was checked."""
    return frozenset(
        (
            (row.note_id, row.passage_id),
            (row.other_note_id, row.other_passage_id),
        )
    )


def _sides(row: ContradictionRow, note_id: UUID) -> tuple[Line, Line]:
    """This note's line, then the other one. For open rows, which have quotes."""
    first = Line.model_validate(
        {"note_id": row.note_id, "passage_id": row.passage_id, "quote": row.quote}
    )
    second = Line.model_validate(
        {
            "note_id": row.other_note_id,
            "passage_id": row.other_passage_id,
            "quote": row.other_quote,
        }
    )
    return (first, second) if row.note_id == note_id else (second, first)


def _same(dismissed: ContradictionRow, new: NewContradiction) -> bool:
    """The same two paragraphs, and about the same words.

    A model quotes a little differently each time, so overlapping words count.
    Without the words, the paragraphs are enough.
    """
    if _pair(dismissed) != frozenset((_key(new.here), _key(new.there))):
        return False
    old = {
        (dismissed.note_id, dismissed.passage_id): dismissed.quote,
        (dismissed.other_note_id, dismissed.other_passage_id): dismissed.other_quote,
    }
    return all(_overlaps(old[_key(line)], line.quote) for line in (new.here, new.there))


def _overlaps(old: str | None, new: str) -> bool:
    if old is None:
        return True
    first, second = name_key(old), name_key(new)
    return first in second or second in first


def _row(owner: AccountId) -> ContradictionRow:
    return ContradictionRow(
        id=uuid4(), owner_id=owner, state=ContradictionState.OPEN.value
    )


def _write(row: ContradictionRow, new: NewContradiction) -> ContradictionRow:
    row.note_id = new.here.note_id
    row.passage_id = new.here.passage_id
    row.quote = new.here.quote
    row.other_note_id = new.there.note_id
    row.other_passage_id = new.there.passage_id
    row.other_quote = new.there.quote
    row.reason = new.reason
    return row
