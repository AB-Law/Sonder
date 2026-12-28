"""The public side of the graph module."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.graph import map_repository, repository
from sonder.graph.deletion import forget_note
from sonder.graph.maps import NoteMaps
from sonder.graph.restore import restore_graph_archive
from sonder.graph.schemas import (
    Backlink,
    BoxPosition,
    GraphArchive,
    Link,
    LinkAcrossWorldsError,
    LinkedNoteNotFoundError,
    LinkError,
    LinkIdReusedError,
    LinkKind,
    LinkNotFoundError,
    MapPosition,
    NewLink,
    Origin,
    OutgoingLink,
    Place,
    ReviewState,
    UnknownParagraphError,
)
from sonder.graph.separation import linked_outside
from sonder.graph.tables import LinkRow
from sonder.notes.service import NoteReferences

__all__ = [
    "Backlink",
    "BoxPosition",
    "GraphArchive",
    "Link",
    "LinkAcrossWorldsError",
    "LinkError",
    "LinkIdReusedError",
    "LinkKind",
    "LinkNotFoundError",
    "LinkedNoteNotFoundError",
    "Links",
    "MapPosition",
    "NewLink",
    "NoteMaps",
    "Origin",
    "OutgoingLink",
    "Place",
    "ReviewState",
    "UnknownParagraphError",
    "forget_note",
    "linked_outside",
    "read_graph_archive",
    "restore_graph_archive",
]


class Links:
    """Makes and lists links between the owner's own notes."""

    def __init__(self, database: Database) -> None:
        self._database = database
        self._notes = NoteReferences(database)

    async def create(self, owner: AccountId, new: NewLink) -> Link:
        """Store a link you made. Sending the same one again changes nothing."""
        async with self._database.transaction() as session:
            stored = await repository.by_id(session, owner, new.link_id)
        if stored is not None:
            return _same(stored, new)
        await self._check_ends(owner, new)
        async with self._database.transaction() as session:
            await repository.add_if_new(session, owner, new)
            row = await repository.by_id(session, owner, new.link_id)
            # Not there means another account has the ID.
            if row is None:
                raise LinkIdReusedError(new.link_id)
            return _same(row, new)

    async def rename(self, owner: AccountId, link_id: UUID, kind: LinkKind) -> Link:
        """Change what a link says the two notes are to each other."""
        async with self._database.transaction() as session:
            row = await _existing(session, owner, link_id)
            await self._check_worlds(owner, {row.from_id, row.to_id}, kind)
            row.kind = kind
            return _to_link(row)

    async def remove(self, owner: AccountId, link_id: UUID) -> None:
        """Delete the link. Both notes stay as they are."""
        async with self._database.transaction() as session:
            await session.delete(await _existing(session, owner, link_id))

    async def outgoing(
        self, owner: AccountId, note_id: UUID
    ) -> tuple[OutgoingLink, ...]:
        await self._check_note(owner, note_id)
        async with self._database.transaction() as session:
            rows = await repository.accepted_from(session, owner, note_id)
        names = await self._notes.names(owner, {row.to_id for row in rows})
        return tuple(
            OutgoingLink(link=_to_link(row), target_name=names.get(row.to_id))
            for row in rows
        )

    async def backlinks(self, owner: AccountId, note_id: UUID) -> tuple[Backlink, ...]:
        """What links to this note."""
        await self._check_note(owner, note_id)
        async with self._database.transaction() as session:
            rows = await repository.accepted_to(session, owner, note_id)
        sources = {row.from_id for row in rows}
        names = await self._notes.names(owner, sources)
        journal = await self._notes.journal_notes(owner, sources)
        edited = await self._notes.edit_times(owner, sources)
        texts = await self._notes.paragraph_texts(
            owner,
            {(row.from_id, row.passage_id) for row in rows if row.passage_id},
        )
        return tuple(
            Backlink(
                link=_to_link(row),
                source_name=names[row.from_id],
                passage_text=texts.get((row.from_id, row.passage_id))
                if row.passage_id
                else None,
                source_is_journal=row.from_id in journal,
                source_edited_at=edited[row.from_id],
            )
            for row in rows
        )

    async def _check_note(self, owner: AccountId, note_id: UUID) -> None:
        if not await self._notes.names(owner, [note_id]):
            raise LinkedNoteNotFoundError(note_id)

    async def _check_ends(self, owner: AccountId, new: NewLink) -> None:
        ends = {new.from_note_id, new.to_note_id}
        if len(await self._notes.names(owner, ends)) != len(ends):
            raise LinkedNoteNotFoundError(new.link_id)
        await self._check_worlds(owner, ends, new.kind)
        if new.passage_id is None:
            return
        paragraph = (new.from_note_id, new.passage_id)
        if not await self._notes.paragraph_texts(owner, [paragraph]):
            raise UnknownParagraphError(new.passage_id)

    async def _check_worlds(
        self, owner: AccountId, ends: set[UUID], kind: LinkKind
    ) -> None:
        """The database refuses it too. This says why."""
        if kind is LinkKind.BASED_ON:
            return
        worlds = await self._notes.worlds(owner, ends)
        if len(set(worlds.values())) > 1:
            raise LinkAcrossWorldsError


async def read_graph_archive(session: AsyncSession, owner: AccountId) -> GraphArchive:
    """Give it a snapshot session, so it agrees with the notes read with it."""
    links = await repository.all_of(session, owner)
    boxes = await map_repository.all_of(session, owner)
    return GraphArchive(
        links=tuple(_to_link(row) for row in links),
        map_positions=tuple(
            MapPosition(map_note_id=b.map_note_id, note_id=b.note_id, x=b.x, y=b.y)
            for b in boxes
        ),
    )


async def _existing(session: AsyncSession, owner: AccountId, link_id: UUID) -> LinkRow:
    row = await repository.by_id(session, owner, link_id)
    if row is None:
        raise LinkNotFoundError(link_id)
    return row


def _same(stored: LinkRow, sent: NewLink) -> Link:
    """The stored link, if it joins what was sent. It may since have been renamed."""
    ends = (stored.from_id, stored.to_id, stored.passage_id)
    if ends != (sent.from_note_id, sent.to_note_id, sent.passage_id):
        raise LinkIdReusedError(sent.link_id)
    return _to_link(stored)


def _to_link(row: LinkRow) -> Link:
    return Link(
        id=row.id,
        from_note_id=row.from_id,
        to_note_id=row.to_id,
        kind=LinkKind(row.kind),
        passage_id=row.passage_id,
        origin=Origin(row.origin),
        review_state=ReviewState(row.review_state),
        created_at=row.created_at,
    )
