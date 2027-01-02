"""Turns each open question into a card: the two sides, with their sentences."""

from collections.abc import Sequence
from dataclasses import dataclass
from uuid import UUID

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.graph import found_repository
from sonder.graph.families import Families, families
from sonder.graph.found_rules import name_key
from sonder.graph.found_tables import MentionRow
from sonder.graph.review_schemas import About, Card, CardSide
from sonder.graph.suggestion_schemas import Question
from sonder.notes.service import NoteReferences, Notes, ParagraphKey, PrivacyLevel

# A note's name line, and the next one, which usually says who or what it is.
OPENING = 2


@dataclass(frozen=True)
class _Known:
    """What is stored of the owner's items, read once for all the cards."""

    owner: AccountId
    items: Families
    mentions: Sequence[MentionRow]
    # The words of each paragraph that a mention or a question is in.
    texts: dict[ParagraphKey, str]
    levels: dict[ParagraphKey, PrivacyLevel]
    names: dict[UUID, str]
    worlds: dict[UUID, UUID]

    def of(self, entity_id: UUID) -> list[MentionRow]:
        """Everywhere the item and what was merged into it are mentioned."""
        members = {x.id for x in self.items.members(entity_id)}
        return [m for m in self.mentions if m.entity_id in members]

    def private(self, *keys: ParagraphKey) -> bool:
        return any(
            self.levels.get(key, PrivacyLevel.NO_AI) is not PrivacyLevel.CLOUD_ALLOWED
            for key in keys
        )


class Cards:
    def __init__(self, database: Database) -> None:
        self._database = database
        self._references = NoteReferences(database)
        self._notes = Notes(database)

    async def of(
        self, owner: AccountId, questions: tuple[Question, ...]
    ) -> tuple[Card, ...]:
        """In the questions' order. One with nothing left to show is left out."""
        if not questions:
            return ()
        known = await self._known(owner, questions)
        cards: list[Card] = []
        for question in questions:
            if question.target_note_id:
                card = await self._note_card(known, question, question.target_note_id)
            else:
                card = _item_card(known, question)
            if card:
                cards.append(card)
        return tuple(cards)

    async def _known(self, owner: AccountId, questions: tuple[Question, ...]) -> _Known:
        async with self._database.transaction() as session:
            items = await families(session, owner)
            mentions = await found_repository.all_mentions(session, owner)
        keys = {(m.note_id, m.passage_id) for m in mentions}
        keys |= {(q.note_id, q.passage_id) for q in questions}
        notes = {note_id for note_id, _ in keys}
        notes |= {q.target_note_id for q in questions if q.target_note_id}
        return _Known(
            owner=owner,
            items=items,
            mentions=mentions,
            texts=await self._references.paragraph_texts(owner, keys),
            levels=await self._references.paragraph_privacy(owner, keys),
            names=await self._references.names(owner, notes)
            | await self._references.journal_titles(owner, notes),
            worlds=await self._references.worlds(owner, notes),
        )

    async def _note_card(self, known: _Known, question: Question, target: UUID) -> Card:
        note = await self._notes.latest(known.owner, target)
        written = [p for p in note.paragraphs if p.text.strip()][:OPENING]
        keys = [(target, p.id) for p in written]
        levels = await self._references.paragraph_privacy(known.owner, keys)
        private = known.private((question.note_id, question.passage_id)) or any(
            levels.get(key) is not PrivacyLevel.CLOUD_ALLOWED for key in keys
        )
        return Card(
            suggestion_id=question.suggestion_id,
            about=About.NOTE,
            kind=question.kind,
            world_id=known.worlds[question.note_id],
            private=private,
            reason=question.reason,
            first=_said(known, question, notes=None),
            second=CardSide(
                name=question.target_name,
                quote=" ".join(p.text.strip() for p in written),
                note_id=target,
                note_name=question.target_name,
            ),
        )


def _said(known: _Known, question: Question, notes: int | None) -> CardSide:
    """The side that is the question's own sentence."""
    return CardSide(
        name=question.name,
        notes=notes,
        quote=question.quote,
        note_id=question.note_id,
        note_name=known.names.get(question.note_id, ""),
    )


def _item_card(known: _Known, question: Question) -> Card | None:
    if question.target_entity_id is None:
        return None
    theirs = known.of(question.target_entity_id)
    own = _source(known, question)
    # A sentence from another note says more than the one being asked about.
    shown = [
        m for m in theirs if m.quote in known.texts.get((m.note_id, m.passage_id), "")
    ]
    if own is None or not shown:
        return None
    best = max(shown, key=lambda m: (m.note_id != question.note_id, m.created_at))
    mine = known.of(own)
    return Card(
        suggestion_id=question.suggestion_id,
        about=About.ITEMS,
        kind=question.kind,
        world_id=known.worlds[question.note_id],
        private=known.private(
            (best.note_id, best.passage_id), (question.note_id, question.passage_id)
        ),
        reason=question.reason,
        first=CardSide(
            name=question.target_name,
            notes=len({m.note_id for m in theirs}),
            quote=best.quote,
            note_id=best.note_id,
            note_name=known.names.get(best.note_id, ""),
        ),
        second=_said(known, question, notes=len({m.note_id for m in mine})),
        mentions=len(theirs) + len(mine),
    )


def _source(known: _Known, question: Question) -> UUID | None:
    """The item the question's name stands for in its note."""
    for mention in known.mentions:
        row = known.items.get(mention.entity_id)
        if (
            row
            and mention.note_id == question.note_id
            and row.kind == question.kind
            and name_key(row.name) == name_key(question.name)
        ):
            return row.id
    return None
