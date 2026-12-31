"""The links a graph draws, each with its paragraph. For every graph view."""

from collections.abc import Collection
from uuid import UUID

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.graph import near_repository
from sonder.graph.schemas import Frozen, LinkKind, Origin
from sonder.notes.service import NoteReferences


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


async def read_links(
    database: Database, owner: AccountId, link_ids: Collection[UUID]
) -> tuple[NearLink, ...]:
    """The owner's links of these IDs, oldest first."""
    async with database.transaction() as session:
        rows = await near_repository.by_ids(session, owner, link_ids)
    texts = await NoteReferences(database).paragraph_texts(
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
