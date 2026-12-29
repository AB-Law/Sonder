"""The questions still to be answered, as they stand now.

One is left out while it cannot be answered: its sentence changed, the name was
removed from the note, its two sides are in different worlds or already one.
"""

from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import select

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.graph import found_repository, reason_service, repository
from sonder.graph.families import Families, families
from sonder.graph.found_rules import name_key
from sonder.graph.found_schemas import FoundKind
from sonder.graph.suggestion_schemas import Question, SuggestionState
from sonder.graph.suggestion_tables import SuggestionRow
from sonder.notes.service import NoteReferences


class Questions:
    def __init__(self, database: Database) -> None:
        self._database = database
        self._notes = NoteReferences(database)

    async def open(
        self, owner: AccountId, note_id: UUID | None = None
    ) -> tuple[Question, ...]:
        """Oldest first: one note's, or all of the owner's."""
        query = (
            select(SuggestionRow)
            .where(
                SuggestionRow.owner_id == owner,
                SuggestionRow.state == SuggestionState.OPEN,
            )
            .order_by(SuggestionRow.created_at, SuggestionRow.id)
        )
        if note_id is not None:
            query = query.where(SuggestionRow.note_id == note_id)
        async with self._database.transaction() as session:
            rows = (await session.scalars(query)).all()
            items = await families(session, owner)
            sources = {x.note_id for x in rows}
            mentioned = {
                (source, item.kind, name_key(item.name)): items.head(item.id).id
                for source in sources
                for _, item in await found_repository.mentions_in(
                    session, owner, source
                )
            }
            linked = {
                (source, link.to_id)
                for source in sources
                for link in await repository.accepted_from(session, owner, source)
            }
        rows = [
            x
            for x in rows
            if (x.note_id, x.kind, name_key(x.name)) in mentioned
            and (x.note_id, x.target_note_id) not in linked
        ]
        return await self._answerable(owner, rows, items, mentioned)

    async def _answerable(
        self,
        owner: AccountId,
        rows: Sequence[SuggestionRow],
        items: Families,
        mentioned: dict[tuple[UUID, str, str], UUID],
    ) -> tuple[Question, ...]:
        said = {x.id: reason_service.stored(x) for x in rows}
        sources = {s.key for r in said.values() if r for s in r.sources}
        notes = {x.note_id for x in rows} | {
            x.target_note_id for x in rows if x.target_note_id
        }
        notes |= {note_id for note_id, _ in sources}
        worlds = await self._notes.worlds(owner, notes)
        names = await self._notes.names(owner, notes)
        texts = await self._notes.paragraph_texts(
            owner, sources | {(x.note_id, x.passage_id) for x in rows}
        )
        found: list[Question] = []
        for row in rows:
            if row.quote not in texts.get((row.note_id, row.passage_id), ""):
                continue
            source = mentioned[row.note_id, row.kind, name_key(row.name)]
            if row.target_note_id:
                if worlds.get(row.target_note_id) != worlds[row.note_id]:
                    continue
                target_entity, target = None, names.get(row.target_note_id, "")
            elif row.target_entity_id:
                head = items.head(row.target_entity_id)
                if head.id == source or head.world_id != worlds[row.note_id]:
                    continue
                target_entity, target = head.id, head.name
            else:
                continue
            found.append(
                Question(
                    suggestion_id=row.id,
                    note_id=row.note_id,
                    passage_id=row.passage_id,
                    kind=FoundKind(row.kind),
                    name=row.name,
                    quote=row.quote,
                    target_note_id=row.target_note_id,
                    target_entity_id=target_entity,
                    target_name=target,
                    reason=reason_service.still_said(
                        said[row.id], texts, worlds, worlds[row.note_id]
                    ),
                )
            )
        return tuple(found)
