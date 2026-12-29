"""What would change if the new set of results took the current one's place.

The switch is made, looked at and undone, so this shows exactly what accepting
would give, your decisions applied.
"""

from collections.abc import Sequence
from typing import Literal
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.graph import decisions, found_repository, suggestion_storing
from sonder.graph.families import families
from sonder.graph.found_rules import name_key
from sonder.graph.result_set_service import switch
from sonder.graph.schemas import Frozen, Origin
from sonder.graph.suggestion_schemas import SuggestionState
from sonder.notes.service import NoteReferences

__all__ = ["Change", "Comparison", "Comparisons", "Totals"]

_QUOTE_LENGTH = 200


class Totals(Frozen):
    items: int
    links: int
    questions: int


class Change(Frozen):
    """A person, place, idea or link that only one of the two sets has."""

    kind: Literal["person", "place", "idea", "link"]
    # The item's name, or that of the note the link is from.
    name: str
    # The note a link goes to. Empty for an item.
    to_name: str = ""
    # The note the quote is from.
    note_id: UUID
    note_name: str
    quote: str


class Comparison(Frozen):
    current: Totals
    new: Totals
    # Your approvals, rejections and merges, which the new set keeps.
    answers_kept: int
    added: tuple[Change, ...]
    gone: tuple[Change, ...]


Item = tuple[UUID, str, str]
Pair = tuple[UUID, UUID]


class _State(Frozen):
    """What one set holds, as far as comparing needs."""

    # World, kind and name key, to the name, a note and its words.
    items: dict[Item, tuple[str, UUID, str]]
    # From and to, to the paragraph that holds the link and its words.
    links: dict[Pair, tuple[UUID | None, str]]
    questions: int


class _Look(Frozen):
    before: _State
    after: _State
    answers: int


class _Undo(Exception):
    """Rolls the look at the switch back."""


class Comparisons:
    def __init__(self, database: Database) -> None:
        self._database = database
        self._notes = NoteReferences(database)

    async def of(self, owner: AccountId, set_id: UUID) -> Comparison:
        """Changes nothing. Raises NoSuchResultSetError."""
        look = await self._look(owner, set_id)
        return Comparison(
            current=_totals(look.before),
            new=_totals(look.after),
            answers_kept=look.answers,
            added=await self._changes(owner, look.after, look.before),
            gone=await self._changes(owner, look.before, look.after),
        )

    async def _look(self, owner: AccountId, set_id: UUID) -> _Look:
        looked: list[_Look] = []
        try:
            async with self._database.transaction() as session:
                before = await self._state(session, owner)
                answers = await _answers(session, owner)
                await switch(session, self._database, owner, set_id)
                after = await self._state(session, owner)
                looked.append(_Look(before=before, after=after, answers=answers))
                raise _Undo
        except _Undo:
            pass
        return looked[0]

    async def _state(self, session: AsyncSession, owner: AccountId) -> _State:
        items = await families(session, owner)
        mentions = await found_repository.all_mentions(session, owner)
        links = [
            x
            for x in await found_repository.all_links(session, owner)
            if x.origin == Origin.AI
        ]
        texts = await self._notes.paragraph_texts(
            owner,
            {(x.note_id, x.passage_id) for x in mentions}
            | {(x.from_id, x.passage_id) for x in links if x.passage_id},
        )
        found: dict[Item, tuple[str, UUID, str]] = {}
        for mention in mentions:
            if mention.quote in texts.get((mention.note_id, mention.passage_id), ""):
                head = items.head(mention.entity_id)
                key = (head.world_id, head.kind, name_key(head.name))
                found.setdefault(key, (head.name, mention.note_id, mention.quote))
        questions = 0
        for note_id in {x.note_id for x in mentions}:
            rows = await suggestion_storing.of_note(session, owner, note_id)
            questions += sum(x.state == SuggestionState.OPEN for x in rows)
        return _State(
            items=found,
            links={
                (x.from_id, x.to_id): (
                    x.passage_id,
                    x.quote or texts.get((x.from_id, x.passage_id), "")
                    if x.passage_id
                    else "",
                )
                for x in links
            },
            questions=questions,
        )

    async def _changes(
        self, owner: AccountId, here: _State, there: _State
    ) -> tuple[Change, ...]:
        """What `here` has and `there` does not."""
        items = [key for key in here.items if key not in there.items]
        links = [pair for pair in here.links if pair not in there.links]
        ids = {here.items[key][1] for key in items}
        ids |= {end for pair in links for end in pair}
        names = await self._notes.names(owner, ids)
        return (*_item_changes(here, items, names), *_link_changes(here, links, names))


def _item_changes(
    state: _State, keys: Sequence[Item], names: dict[UUID, str]
) -> list[Change]:
    found: list[Change] = []
    for key in keys:
        name, note_id, quote = state.items[key]
        found.append(
            Change.model_validate(
                {
                    "kind": key[1],
                    "name": name,
                    "note_id": note_id,
                    "note_name": names.get(note_id, ""),
                    "quote": quote[:_QUOTE_LENGTH],
                }
            )
        )
    return found


def _link_changes(
    state: _State, pairs: Sequence[Pair], names: dict[UUID, str]
) -> list[Change]:
    return [
        Change(
            kind="link",
            name=names.get(one, ""),
            to_name=names.get(other, ""),
            note_id=one,
            note_name=names.get(one, ""),
            quote=state.links[one, other][1][:_QUOTE_LENGTH],
        )
        for one, other in pairs
    ]


def _totals(state: _State) -> Totals:
    return Totals(
        items=len(state.items), links=len(state.links), questions=state.questions
    )


async def _answers(session: AsyncSession, owner: AccountId) -> int:
    """One for each rejection, answered question and merge you made by hand."""
    rejected = len(await decisions.all_of(session, owner))
    items = await found_repository.all_entities(session, owner)
    rows = await suggestion_storing.all_of(session, owner)
    answered = sum(x.state != SuggestionState.OPEN for x in rows)
    by_answer = {x.merged_entity_id for x in rows}
    by_hand = sum(x.merged_into is not None and x.id not in by_answer for x in items)
    return rejected + answered + by_hand
