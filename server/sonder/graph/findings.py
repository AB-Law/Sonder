"""What AI found in your notes: storing it, showing it and rejecting it."""

from collections.abc import Sequence
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.graph import decisions, found_repository, suggestion_storing
from sonder.graph.families import Families, families
from sonder.graph.found_schemas import (
    AiLink,
    FoundAcrossWorldsError,
    FoundInNote,
    FoundKind,
    FoundMention,
    FoundNoteNotFoundError,
    MentionNotFoundError,
    NewSuggestion,
    NoteFindings,
    QuoteNotInNoteError,
)
from sonder.graph.found_storing import NoteStore
from sonder.graph.found_tables import EntityRow, MentionRow
from sonder.graph.tables import LinkRow
from sonder.graph.views import to_link
from sonder.notes.service import (
    NoteReferences,
    PrivacyLevel,
    lock_note,
    strictest,
)


class Findings:
    """Every method takes the owner, and sees that owner's things only."""

    def __init__(self, database: Database) -> None:
        self._database = database
        self._notes = NoteReferences(database)

    async def store(self, owner: AccountId, found: NoteFindings) -> None:
        """All of it or nothing. Storing the same again changes nothing.

        What was rejected is left out. Your own links are never touched.
        """
        async with self._database.transaction() as session:
            await self.store_in(session, owner, found)

    async def store_in(
        self, session: AsyncSession, owner: AccountId, found: NoteFindings
    ) -> None:
        """The same, in a transaction the caller commits."""
        # Waits for a save or a deletion of this note.
        if not await lock_note(session, owner, found.note_id):
            raise FoundNoteNotFoundError(found.note_id)
        await self._check_quotes(owner, found)
        world = await self._one_world(owner, found)
        note = NoteStore(session, owner, found.note_id, world)
        await note.mentions(found.mentions)
        await note.links(found.links)
        await suggestion_storing.keep(
            session, owner, found.note_id, await self._askable(owner, found)
        )

    async def of_note(self, owner: AccountId, note_id: UUID) -> FoundInNote:
        """What was found in a note, leaving out quotes no longer in its text."""
        if not await self._notes.names(owner, [note_id]):
            raise FoundNoteNotFoundError(note_id)
        async with self._database.transaction() as session:
            mentions = await found_repository.mentions_in(session, owner, note_id)
            links = await found_repository.ai_links_from(session, owner, note_id)
            items = await families(session, owner)
        return FoundInNote(
            mentions=await self._shown(owner, note_id, mentions, items),
            # Related notes are listed apart, by `RelatedNotes`.
            links=await self._levelled(
                owner, note_id, [x for x in links if x.reason is None]
            ),
        )

    async def reject_mention(self, owner: AccountId, mention_id: UUID) -> None:
        """Remove a found item from its note, and do not find it there again."""
        async with self._database.transaction() as session:
            row = await _mention(session, owner, mention_id)
            item = await found_repository.entity(session, owner, row.entity_id)
            if item is None:
                raise MentionNotFoundError(mention_id)
            members = await families(session, owner)
            same = {x.id for x in members.members(item.id)}
            removed: set[str] = set()
            for other, entity in await found_repository.mentions_in(
                session, owner, row.note_id
            ):
                if entity.id in same:
                    removed.add(entity.name)
                    await session.delete(other)
            # Each name it goes by here, so that reading finds none of them again.
            for name in removed:
                kind = FoundKind(item.kind)
                decisions.reject_item(session, owner, row.note_id, kind, name)
            await session.flush()
            await found_repository.drop_unmentioned(session, owner)

    async def _check_quotes(self, owner: AccountId, found: NoteFindings) -> None:
        said = [
            (x.passage_id, x.quote)
            for x in (*found.mentions, *found.links, *found.suggestions)
        ]
        texts = await self._notes.paragraph_texts(
            owner, {(found.note_id, passage) for passage, _ in said}
        )
        for passage, quote in said:
            if quote not in texts.get((found.note_id, passage), ""):
                raise QuoteNotInNoteError(passage)

    async def _one_world(self, owner: AccountId, found: NoteFindings) -> UUID:
        ids = {found.note_id, *(x.to_note_id for x in found.links)}
        worlds = await self._notes.worlds(owner, ids)
        if len(worlds) != len(ids):
            raise FoundNoteNotFoundError(found.note_id)
        if len(set(worlds.values())) > 1:
            raise FoundAcrossWorldsError
        return worlds[found.note_id]

    async def _askable(
        self, owner: AccountId, found: NoteFindings
    ) -> tuple[NewSuggestion, ...]:
        """Those whose other note is in this one's world. Never another's."""
        targets = {x.target_note_id for x in found.suggestions if x.target_note_id}
        worlds = await self._notes.worlds(owner, {found.note_id, *targets})
        here = worlds[found.note_id]
        return tuple(
            x
            for x in found.suggestions
            if x.target_note_id is None or worlds.get(x.target_note_id) == here
        )

    async def _shown(
        self,
        owner: AccountId,
        note_id: UUID,
        rows: Sequence[tuple[MentionRow, EntityRow]],
        items: Families,
    ) -> tuple[FoundMention, ...]:
        keys = {(note_id, mention.passage_id) for mention, _ in rows}
        texts = await self._notes.paragraph_texts(owner, keys)
        levels = await self._notes.paragraph_privacy(owner, keys)
        return tuple(
            FoundMention(
                mention_id=mention.id,
                entity_id=items.head(entity.id).id,
                kind=FoundKind(entity.kind),
                name=items.head(entity.id).name,
                as_name=entity.name,
                passage_id=mention.passage_id,
                quote=mention.quote,
                level=levels[note_id, mention.passage_id],
            )
            for mention, entity in rows
            if mention.quote in texts.get((note_id, mention.passage_id), "")
        )

    async def _levelled(
        self, owner: AccountId, note_id: UUID, rows: Sequence[LinkRow]
    ) -> tuple[AiLink, ...]:
        """A link whose paragraph is gone can no longer be judged, so no AI."""
        keys = {(note_id, x.passage_id) for x in rows if x.passage_id}
        levels = await self._notes.paragraph_privacy(owner, keys)
        targets = await self._notes.privacy(owner, {x.to_id for x in rows})
        return tuple(
            AiLink(
                link=to_link(row),
                level=strictest(
                    [
                        levels.get((note_id, row.passage_id), PrivacyLevel.NO_AI)
                        if row.passage_id
                        else PrivacyLevel.NO_AI,
                        targets.get(row.to_id, PrivacyLevel.NO_AI),
                    ]
                ),
            )
            for row in rows
        )


async def _mention(
    session: AsyncSession, owner: AccountId, mention_id: UUID
) -> MentionRow:
    row = await session.get(MentionRow, mention_id)
    if row is None or row.owner_id != owner:
        raise MentionNotFoundError(mention_id)
    return row
