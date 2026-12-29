"""What is already known of one world's people, places and ideas, for matching."""

from uuid import UUID

from sqlalchemy import select

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.graph import decisions
from sonder.graph.families import families
from sonder.graph.found_schemas import FoundKind
from sonder.graph.found_tables import EntityRow, MentionRow
from sonder.graph.schemas import Frozen


class KnownItem(Frozen):
    """A found item and the paragraphs that mention it, newest first."""

    entity_id: UUID
    kind: FoundKind
    name: str
    # The other names it goes by, from items merged into it.
    also: tuple[str, ...] = ()
    # Each is a note ID and the ID of one of its paragraphs.
    passages: tuple[tuple[UUID, UUID], ...]


class KnownItems:
    """Every method takes the owner, and sees that owner's things only."""

    def __init__(self, database: Database) -> None:
        self._database = database

    async def in_world(
        self, owner: AccountId, world_id: UUID, besides: UUID
    ) -> tuple[KnownItem, ...]:
        """Items mentioned in notes other than `besides`, oldest item first."""
        query = (
            select(EntityRow, MentionRow.note_id, MentionRow.passage_id)
            .join(MentionRow, MentionRow.entity_id == EntityRow.id)
            .where(
                EntityRow.owner_id == owner,
                EntityRow.world_id == world_id,
                MentionRow.note_id != besides,
            )
            .order_by(EntityRow.created_at, EntityRow.id, MentionRow.created_at.desc())
        )
        passages: dict[UUID, list[tuple[UUID, UUID]]] = {}
        names: dict[UUID, list[str]] = {}
        async with self._database.transaction() as session:
            items = await families(session, owner)
            for row, note_id, passage_id in await session.execute(query):
                head = items.head(row.id)
                passages.setdefault(head.id, []).append((note_id, passage_id))
                names.setdefault(head.id, []).append(row.name)
            return tuple(
                KnownItem(
                    entity_id=key,
                    kind=FoundKind(items.head(key).kind),
                    name=items.head(key).name,
                    also=tuple(
                        dict.fromkeys(
                            x for x in names[key] if x != items.head(key).name
                        )
                    ),
                    passages=tuple(found),
                )
                for key, found in passages.items()
            )

    async def rejected_in(
        self, owner: AccountId, note_id: UUID
    ) -> frozenset[tuple[str, str]]:
        """The kind and `name_key` of each item you rejected in this note."""
        async with self._database.transaction() as session:
            found = await decisions.rejected_items(session, owner, note_id)
        return frozenset(found)

    async def unwanted_links(self, owner: AccountId, note_id: UUID) -> frozenset[UUID]:
        """The notes you removed an AI link to or from."""
        async with self._database.transaction() as session:
            return await decisions.rejected_links(session, owner, note_id)
