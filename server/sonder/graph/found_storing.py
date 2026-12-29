"""Replaces what one note holds with what was just found, in one transaction.

The caller has locked the note and checked the findings.
"""

from uuid import UUID, uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.graph import decisions, found_repository, suggestion_storing
from sonder.graph.families import families
from sonder.graph.found_rules import name_key
from sonder.graph.found_schemas import (
    FoundAcrossWorldsError,
    NewAiLink,
    NewMention,
    UnknownEntityError,
)
from sonder.graph.found_tables import EntityRow, MentionRow
from sonder.graph.schemas import Origin, ReviewState
from sonder.graph.tables import LinkRow


class NoteStore:
    """The findings of one note being stored."""

    def __init__(
        self, session: AsyncSession, owner: AccountId, note_id: UUID, world: UUID
    ) -> None:
        self._session = session
        self._owner = owner
        self._note_id = note_id
        self._world = world

    async def mentions(self, found: tuple[NewMention, ...]) -> None:
        """A mention found again keeps its ID. One no longer found is removed."""
        stored = await found_repository.mentions_in(
            self._session, self._owner, self._note_id
        )
        old = {(m.entity_id, m.passage_id, m.quote): m for m, _ in stored}
        named = {(e.kind, name_key(e.name)): e.id for _, e in stored}
        rejected = await decisions.rejected_items(
            self._session, self._owner, self._note_id
        )
        kept: set[tuple[UUID, UUID, str]] = set()
        for item in found:
            key = (item.kind.value, name_key(item.name))
            if key in rejected:
                continue
            entity_id = await self._entity_for(item, named.get(key))
            named[key] = entity_id
            place = (entity_id, item.passage_id, item.quote)
            if place not in kept and place not in old:
                self._add_mention(entity_id, item)
            kept.add(place)
        for place, mention in old.items():
            if place not in kept:
                await self._session.delete(mention)
        await self._session.flush()
        await found_repository.drop_unmentioned(self._session, self._owner)

    async def _entity_for(self, item: NewMention, known: UUID | None) -> UUID:
        """The match given, or the one this note already had, or a new one."""
        if item.entity_id is not None:
            return await self._matched(item, item.entity_id)
        if known is not None:
            return known
        row = EntityRow(
            id=uuid4(),
            owner_id=self._owner,
            kind=item.kind.value,
            name=" ".join(item.name.split()),
            world_id=self._world,
        )
        self._session.add(row)
        await self._session.flush()
        return row.id

    async def _matched(self, item: NewMention, entity_id: UUID) -> UUID:
        row = await found_repository.entity(self._session, self._owner, entity_id)
        if row is None or row.kind != item.kind:
            raise UnknownEntityError(entity_id)
        if row.world_id != self._world:
            raise FoundAcrossWorldsError
        items = await families(self._session, self._owner)
        return items.named(row.id, item.name).id

    def _add_mention(self, entity_id: UUID, item: NewMention) -> None:
        self._session.add(
            MentionRow(
                id=uuid4(),
                owner_id=self._owner,
                entity_id=entity_id,
                note_id=self._note_id,
                passage_id=item.passage_id,
                quote=item.quote,
            )
        )

    async def links(self, found: tuple[NewAiLink, ...]) -> None:
        """One AI link to each note, and none where there is already a link."""
        touching = await found_repository.links_touching(
            self._session, self._owner, self._note_id
        )
        old = {
            x.to_id: x
            for x in touching
            if x.from_id == self._note_id and x.origin == Origin.AI
        }
        replaceable = {x.id for x in old.values()}
        taken = {
            end
            for x in touching
            if x.id not in replaceable
            for end in (x.from_id, x.to_id)
        }
        taken |= await decisions.rejected_links(
            self._session, self._owner, self._note_id
        )
        taken |= await suggestion_storing.refused_notes(
            self._session, self._owner, self._note_id
        )
        # A link you said yes to stays, whether or not AI finds it again.
        kept = await suggestion_storing.confirmed_notes(
            self._session, self._owner, self._note_id
        )
        wanted: dict[UUID, NewAiLink] = {}
        for link in found:
            if link.to_note_id != self._note_id and link.to_note_id not in taken:
                wanted.setdefault(link.to_note_id, link)
        for to_id, link in wanted.items():
            self._put_link(link, old.get(to_id))
        for to_id, row in old.items():
            # A related note is not something reading finds, so it stays.
            if to_id not in wanted and to_id not in kept and row.reason is None:
                await self._session.delete(row)

    def _put_link(self, link: NewAiLink, row: LinkRow | None) -> None:
        if row is not None:
            row.kind, row.passage_id = link.kind.value, link.passage_id
            # The text now names the other note, which says more than "related".
            row.reason = row.quote = row.to_quote = row.to_passage_id = None
            return
        self._session.add(
            LinkRow(
                id=uuid4(),
                owner_id=self._owner,
                from_id=self._note_id,
                to_id=link.to_note_id,
                passage_id=link.passage_id,
                kind=link.kind.value,
                origin=Origin.AI.value,
                review_state=ReviewState.ACCEPTED.value,
            )
        )
