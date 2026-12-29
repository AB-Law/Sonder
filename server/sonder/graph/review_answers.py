"""A yes with a change: keep the other name, or link a different note."""

from uuid import UUID, uuid4

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.graph import found_repository, repository, suggestion_storing
from sonder.graph.answering import Answers, link_to
from sonder.graph.families import families
from sonder.graph.found_rules import name_key
from sonder.graph.found_schemas import FoundAcrossWorldsError
from sonder.graph.merging import merge_in
from sonder.graph.questions import Questions
from sonder.graph.review_schemas import Picked
from sonder.graph.suggestion_schemas import (
    Question,
    SuggestionNotFoundError,
    SuggestionState,
)
from sonder.graph.suggestion_tables import SuggestionRow
from sonder.graph.tables import LinkRow
from sonder.notes.service import NoteReferences


class EditedAnswers:
    """Every method takes the owner, and raises SuggestionNotFoundError."""

    def __init__(self, database: Database) -> None:
        self._database = database
        self._questions = Questions(database)
        self._answers = Answers(database)
        self._notes = NoteReferences(database)

    async def approve_as_new_name(self, owner: AccountId, suggestion_id: UUID) -> None:
        """Merge the two items under the newer name, not the one you had."""
        asked = await self._asked(owner, suggestion_id)
        if asked.target_entity_id is None:
            raise SuggestionNotFoundError(suggestion_id)
        async with self._database.transaction() as session:
            row = await _row(session, owner, suggestion_id)
            for _, item in await found_repository.mentions_in(
                session, owner, row.note_id
            ):
                if item.kind == row.kind and name_key(item.name) == name_key(row.name):
                    source = (await families(session, owner)).head(item.id).id
                    row.merged_entity_id = await merge_in(
                        session, owner, source, asked.target_entity_id
                    )
                    row.state = SuggestionState.APPROVED.value
                    row.decided_at = func.now()
                    return
            raise SuggestionNotFoundError(suggestion_id)

    async def approve_other_note(
        self, owner: AccountId, suggestion_id: UUID, note_id: UUID
    ) -> Picked:
        """Link the sentence to this note instead, and say no to the one asked.

        Raises FoundAcrossWorldsError too.
        """
        asked = await self._asked(owner, suggestion_id)
        if asked.target_note_id is None or note_id == asked.note_id:
            raise SuggestionNotFoundError(suggestion_id)
        if note_id == asked.target_note_id:
            await self._answers.approve(owner, suggestion_id)
            return Picked(picked_id=suggestion_id, created=False)
        worlds = await self._notes.worlds(owner, [asked.note_id, note_id])
        if note_id not in worlds:
            raise SuggestionNotFoundError(suggestion_id)
        if worlds[note_id] != worlds[asked.note_id]:
            raise FoundAcrossWorldsError
        async with self._database.transaction() as session:
            return await _pick(session, owner, suggestion_id, note_id)

    async def unpick(
        self, owner: AccountId, suggestion_id: UUID, picked_id: UUID
    ) -> None:
        """Undo a pick that made a new answer: forget it, and ask again."""
        async with self._database.transaction() as session:
            row = await _row(session, owner, suggestion_id)
            picked = await _row(session, owner, picked_id)
            await session.execute(
                delete(LinkRow).where(
                    LinkRow.owner_id == owner, LinkRow.id == picked.id
                )
            )
            await session.delete(picked)
            row.state = SuggestionState.OPEN.value
            row.decided_at = None

    async def _asked(self, owner: AccountId, suggestion_id: UUID) -> Question:
        for question in await self._questions.open(owner):
            if question.suggestion_id == suggestion_id:
                return question
        raise SuggestionNotFoundError(suggestion_id)


async def _row(
    session: AsyncSession, owner: AccountId, suggestion_id: UUID
) -> SuggestionRow:
    row = await session.scalar(
        select(SuggestionRow).where(
            SuggestionRow.id == suggestion_id, SuggestionRow.owner_id == owner
        )
    )
    if row is None:
        raise SuggestionNotFoundError(suggestion_id)
    return row


async def _pick(
    session: AsyncSession, owner: AccountId, suggestion_id: UUID, note_id: UUID
) -> Picked:
    row = await _row(session, owner, suggestion_id)
    picked = next(
        (
            x
            for x in await suggestion_storing.of_note(session, owner, row.note_id)
            if x.target_note_id == note_id
            and x.kind == row.kind
            and name_key(x.name) == name_key(row.name)
        ),
        None,
    )
    created = picked is None
    if picked is None:
        picked = SuggestionRow(
            id=uuid4(),
            owner_id=owner,
            note_id=row.note_id,
            passage_id=row.passage_id,
            kind=row.kind,
            name=row.name,
            quote=row.quote,
            target_note_id=note_id,
            state=SuggestionState.APPROVED.value,
        )
        session.add(picked)
    linked = await repository.accepted_from(session, owner, row.note_id)
    if note_id not in {x.to_id for x in linked}:
        link_to(session, picked, note_id)
    for answered, state in (
        (picked, SuggestionState.APPROVED),
        (row, SuggestionState.REJECTED),
    ):
        answered.state = state.value
        answered.decided_at = func.now()
    return Picked(picked_id=picked.id, created=created)
