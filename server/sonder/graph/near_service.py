"""The data for one note's graph: the notes within two links of it. See near.md."""

from collections.abc import Collection
from dataclasses import dataclass
from uuid import UUID

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.graph import near_repository, near_walk
from sonder.graph.filters import GraphFilter, links_by, wanted_notes
from sonder.graph.near_walk import MOST_NOTES, Edge, Page, Reached
from sonder.graph.schemas import (
    Frozen,
    LinkedNoteNotFoundError,
    LinkKind,
    Origin,
)
from sonder.notes.card_service import NoteCard, note_cards, world_keys
from sonder.notes.match_service import notes_named
from sonder.notes.service import NoteReferences

__all__ = [
    "MOST_NOTES",
    "GraphFilter",
    "NearGraph",
    "NearLink",
    "NearMatch",
    "NearNote",
    "NearNotes",
]


class NearNote(NoteCard):
    id: UUID
    # 0 for the note in the middle.
    steps: int


class NearLink(Frozen):
    id: UUID
    from_note_id: UUID
    to_note_id: UUID
    kind: LinkKind
    # Who made it.
    origin: Origin
    # The paragraph of the first note that holds it, if it was ever in the text.
    passage_id: UUID | None
    # Null with a passage ID means that paragraph has been removed.
    passage_text: str | None


class NearGraph(Frozen):
    # Best first. The note in the middle is always the first.
    notes: tuple[NearNote, ...]
    links: tuple[NearLink, ...]
    # How many notes are within two steps, not counting the middle one.
    total: int
    # Send it as `after` for the next ones. Null when there are no more.
    next: int | None


class NearMatch(Frozen):
    """A note found by name, and the page it is on."""

    note_id: UUID
    # Send it as `after` to get the page that draws it.
    after: int


@dataclass(frozen=True, slots=True)
class _Around:
    """The graph around a note, narrowed, before a page of it is chosen."""

    centre: str
    edges: list[Edge]
    worlds: dict[str, str]
    ranked: tuple[Reached, ...]


class NearNotes:
    """Reads only the owner's notes and links. Another account's are not there."""

    def __init__(self, database: Database) -> None:
        self._database = database
        self._notes = NoteReferences(database)

    async def of_note(
        self,
        owner: AccountId,
        note_id: UUID,
        after: int = 0,
        filters: GraphFilter | None = None,
    ) -> NearGraph:
        """Raises LinkedNoteNotFoundError if there is no such note."""
        near = await self._around(owner, note_id, filters or GraphFilter())
        page = near_walk.page(near.centre, near.ranked, after)
        shown = {one.note_id for one in page.notes}
        home = near.worlds[near.centre]
        link_ids = near_walk.drawn(shown, near.edges, near.worlds, home)
        return await self._graph(
            owner, page, [UUID(x) for x in link_ids], len(near.ranked)
        )

    async def find(
        self,
        owner: AccountId,
        note_id: UUID,
        name: str,
        filters: GraphFilter | None = None,
    ) -> NearMatch | None:
        """The best note with this in its name, among all that `filters` leave.

        Raises LinkedNoteNotFoundError if there is no such note.
        """
        near = await self._around(owner, note_id, filters or GraphFilter())
        async with self._database.transaction() as session:
            named = await notes_named(session, owner, name)
        for place, one in enumerate(near.ranked):
            if one.note_id in named:
                return NearMatch(note_id=UUID(one.note_id), after=place)
        return None

    async def _around(
        self, owner: AccountId, note_id: UUID, filters: GraphFilter
    ) -> _Around:
        async with self._database.transaction() as session:
            edges = await near_repository.accepted_edges(session, owner)
            worlds = await world_keys(session, owner)
            wanted = await wanted_notes(session, owner, filters)
        centre = str(note_id)
        if centre not in worlds:
            raise LinkedNoteNotFoundError(note_id)
        followed = links_by(edges, filters)
        ranked = near_walk.walk(centre, followed, worlds)
        if wanted is not None:
            ranked = near_walk.only(ranked, wanted)
        return _Around(centre, followed, worlds, ranked)

    async def _graph(
        self,
        owner: AccountId,
        page: Page,
        link_ids: Collection[UUID],
        total: int,
    ) -> NearGraph:
        ids = [UUID(one.note_id) for one in page.notes]
        cards = await note_cards(self._database, owner, ids)
        return NearGraph(
            notes=tuple(
                _note(note_id, one, cards[note_id])
                for note_id, one in zip(ids, page.notes, strict=True)
                # A note can be deleted between the two reads.
                if note_id in cards
            ),
            links=await self._links(owner, link_ids),
            total=total,
            next=page.next,
        )

    async def _links(
        self, owner: AccountId, link_ids: Collection[UUID]
    ) -> tuple[NearLink, ...]:
        async with self._database.transaction() as session:
            rows = await near_repository.by_ids(session, owner, link_ids)
        texts = await self._notes.paragraph_texts(
            owner,
            {(row.from_id, row.passage_id) for row in rows if row.passage_id},
        )
        return tuple(
            NearLink(
                id=row.id,
                from_note_id=row.from_id,
                to_note_id=row.to_id,
                kind=LinkKind(row.kind),
                origin=Origin(row.origin),
                passage_id=row.passage_id,
                passage_text=texts.get((row.from_id, row.passage_id))
                if row.passage_id
                else None,
            )
            for row in rows
        )


def _note(note_id: UUID, reached: Reached, card: NoteCard) -> NearNote:
    return NearNote(id=note_id, steps=reached.steps, **card.model_dump())
