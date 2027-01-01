"""The public side of the graph module."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.graph import decisions, repository
from sonder.graph.answering import Answers
from sonder.graph.archive import read_decisions, read_graph_archive
from sonder.graph.archive_schemas import (
    ArchivedEntity,
    ArchivedMention,
    ArchivedSuggestion,
    GraphArchive,
)
from sonder.graph.copying import copy_links
from sonder.graph.deletion import forget_note
from sonder.graph.findings import Findings
from sonder.graph.found_list import (
    FoundList,
    FoundLists,
    FoundPlace,
    ListedItem,
    ListedLink,
)
from sonder.graph.found_rules import name_key
from sonder.graph.found_schemas import (
    NAME_LENGTH,
    AiLink,
    Decision,
    FindingsError,
    FoundAcrossWorldsError,
    FoundInNote,
    FoundKind,
    FoundMention,
    FoundNoteNotFoundError,
    MentionNotFoundError,
    NewAiLink,
    NewMention,
    NewSuggestion,
    NoteFindings,
    NothingRejectedError,
    QuoteNotInNoteError,
    UnknownEntityError,
)
from sonder.graph.known_items import KnownItem, KnownItems
from sonder.graph.maps import NoteMaps
from sonder.graph.merging import Merging
from sonder.graph.putting_back import (
    PuttingBack,
    RemovedItem,
    RemovedLink,
    RemovedPlace,
)
from sonder.graph.questions import Questions
from sonder.graph.restore import restore_graph_archive
from sonder.graph.schemas import (
    Backlink,
    BoxPosition,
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
from sonder.graph.suggestion_schemas import (
    CannotMergeError,
    CannotSplitError,
    EntityNotFoundError,
    Question,
    SuggestionNotFoundError,
    SuggestionState,
)
from sonder.graph.tables import LinkRow
from sonder.graph.views import to_link
from sonder.notes.service import MAIN_WORLD_ID, NoteReferences

__all__ = [
    "NAME_LENGTH",
    "AiLink",
    "Answers",
    "ArchivedEntity",
    "ArchivedMention",
    "ArchivedSuggestion",
    "Backlink",
    "BoxPosition",
    "CannotMergeError",
    "CannotSplitError",
    "Decision",
    "EntityNotFoundError",
    "Findings",
    "FindingsError",
    "FoundAcrossWorldsError",
    "FoundInNote",
    "FoundKind",
    "FoundList",
    "FoundLists",
    "FoundMention",
    "FoundNoteNotFoundError",
    "FoundPlace",
    "GraphArchive",
    "KnownItem",
    "KnownItems",
    "Link",
    "LinkAcrossWorldsError",
    "LinkError",
    "LinkIdReusedError",
    "LinkKind",
    "LinkNotFoundError",
    "LinkedNoteNotFoundError",
    "Links",
    "ListedItem",
    "ListedLink",
    "MapPosition",
    "MentionNotFoundError",
    "Merging",
    "NewAiLink",
    "NewLink",
    "NewMention",
    "NewSuggestion",
    "NoteFindings",
    "NoteMaps",
    "NothingRejectedError",
    "Origin",
    "OutgoingLink",
    "Place",
    "PuttingBack",
    "Question",
    "Questions",
    "QuoteNotInNoteError",
    "RemovedItem",
    "RemovedLink",
    "RemovedPlace",
    "ReviewState",
    "SuggestionNotFoundError",
    "SuggestionState",
    "UnknownEntityError",
    "UnknownParagraphError",
    "copy_links",
    "forget_note",
    "linked_outside",
    "name_key",
    "read_decisions",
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
        kind = new.kind or await self._usual_kind(owner, new)
        await self._check_ends(owner, new, kind)
        new = new.model_copy(update={"kind": kind})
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
            # What you change is yours, so reading the note again leaves it.
            # AI's link was never in the text, so syncing must leave it too.
            if row.origin == Origin.AI:
                row.passage_id = None
            row.reason = row.quote = row.to_quote = row.to_passage_id = None
            row.origin = Origin.YOU
            return to_link(row)

    async def remove(self, owner: AccountId, link_id: UUID) -> None:
        """Delete the link. Both notes stay as they are.

        Removing an AI link also records that you rejected it.
        """
        async with self._database.transaction() as session:
            row = await _existing(session, owner, link_id)
            if row.origin == Origin.AI:
                await decisions.reject_link(session, owner, row.from_id, row.to_id)
            else:
                await session.delete(row)

    async def outgoing(
        self, owner: AccountId, note_id: UUID
    ) -> tuple[OutgoingLink, ...]:
        await self._check_note(owner, note_id)
        async with self._database.transaction() as session:
            rows = await repository.accepted_from(session, owner, note_id)
        names = await self._notes.names(owner, {row.to_id for row in rows})
        return tuple(
            OutgoingLink(link=to_link(row), target_name=names.get(row.to_id))
            for row in rows
        )

    async def backlinks(
        self, owner: AccountId, note_id: UUID, *, related: bool = False
    ) -> tuple[Backlink, ...]:
        """What links to this note. Related notes only if asked for."""
        await self._check_note(owner, note_id)
        async with self._database.transaction() as session:
            to_here = await repository.accepted_to(session, owner, note_id)
        # Details lists related notes on their own. The map draws them all.
        rows = [row for row in to_here if related or row.reason is None]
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
                link=to_link(row),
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

    async def _usual_kind(self, owner: AccountId, new: NewLink) -> LinkKind:
        ends = {new.from_note_id, new.to_note_id}
        worlds = await self._notes.worlds(owner, ends)
        source = worlds.get(new.from_note_id, MAIN_WORLD_ID)
        target = worlds.get(new.to_note_id)
        if source != MAIN_WORLD_ID and target == MAIN_WORLD_ID:
            return LinkKind.BASED_ON
        return LinkKind.RELATES_TO

    async def _check_ends(self, owner: AccountId, new: NewLink, kind: LinkKind) -> None:
        ends = {new.from_note_id, new.to_note_id}
        if len(await self._notes.names(owner, ends)) != len(ends):
            raise LinkedNoteNotFoundError(new.link_id)
        await self._check_worlds(owner, ends, kind)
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
    return to_link(stored)
