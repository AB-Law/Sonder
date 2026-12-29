"""Keeps your answers to questions and your rejections through a switch of sets."""

from collections.abc import Mapping
from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import delete, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.graph import decisions, found_repository
from sonder.graph.families import families
from sonder.graph.found_rules import name_key
from sonder.graph.schemas import LinkKind, Origin
from sonder.graph.suggestion_schemas import SuggestionState
from sonder.graph.suggestion_tables import SuggestionRow
from sonder.graph.tables import LinkRow
from sonder.notes.service import worlds_of

# A column of a row, as it was.
Values = Mapping[str, object]


@dataclass(frozen=True)
class Answered:
    """Your answered questions, and the links a yes made."""

    questions: tuple[SuggestionRow, ...] = ()
    links: tuple[LinkRow, ...] = ()


async def remember_answers(session: AsyncSession, owner: AccountId) -> Answered:
    """The rows are copied, so that they can be stored again."""
    questions = (
        await session.scalars(
            select(SuggestionRow).where(
                SuggestionRow.owner_id == owner,
                SuggestionRow.set_id.is_(None),
                SuggestionRow.state != SuggestionState.OPEN.value,
            )
        )
    ).all()
    yes = [x.id for x in questions if x.state == SuggestionState.APPROVED]
    links = await session.scalars(
        select(LinkRow).where(
            LinkRow.owner_id == owner,
            LinkRow.id.in_(yes),
            LinkRow.origin == Origin.AI.value,
        )
    )
    return Answered(
        questions=tuple(_copy_question(x) for x in questions),
        links=tuple(_copy_link(x) for x in links),
    )


def _copy_question(row: SuggestionRow) -> SuggestionRow:
    return SuggestionRow(
        **{x.key: getattr(row, x.key) for x in SuggestionRow.__table__.columns}
    )


def _copy_link(row: LinkRow) -> LinkRow:
    return LinkRow(**{x.key: getattr(row, x.key) for x in LinkRow.__table__.columns})


async def replay_answers(
    session: AsyncSession,
    database: Database,
    owner: AccountId,
    old: Answered,
    moved: Mapping[UUID, UUID],
) -> None:
    await _retarget(session, owner, moved)
    await _ask_no_more(session, owner, old.questions)
    await _restore_questions(session, owner, old.questions)
    await _restore_links(session, owner, old)
    await _apply_rejections(session, owner)


async def _retarget(
    session: AsyncSession, owner: AccountId, moved: Mapping[UUID, UUID]
) -> None:
    """A new question about an item that is now one of yours asks about yours."""
    rows = await session.scalars(
        select(SuggestionRow).where(SuggestionRow.owner_id == owner)
    )
    for row in rows:
        if target := row.target_entity_id:
            row.target_entity_id = moved.get(target, target)
    await session.flush()


Subject = tuple[UUID, str, str, UUID | None, UUID | None]


def _subject(row: SuggestionRow) -> Subject:
    return (
        row.note_id,
        row.kind,
        name_key(row.name),
        row.target_note_id,
        row.target_entity_id,
    )


async def _ask_no_more(
    session: AsyncSession, owner: AccountId, answered: tuple[SuggestionRow, ...]
) -> None:
    subjects = {_subject(x) for x in answered}
    rows = await session.scalars(
        select(SuggestionRow).where(SuggestionRow.owner_id == owner)
    )
    for row in rows:
        if _subject(row) in subjects:
            await session.delete(row)
    await session.flush()


async def _restore_questions(
    session: AsyncSession, owner: AccountId, answered: tuple[SuggestionRow, ...]
) -> None:
    items = await families(session, owner)
    for row in answered:
        # An item no note mentions any more leaves nothing to remember.
        if row.target_entity_id and items.get(row.target_entity_id) is None:
            continue
        if row.merged_entity_id and items.get(row.merged_entity_id) is None:
            row.merged_entity_id = None
        session.add(row)
    await session.flush()


async def _unlink(
    session: AsyncSession, owner: AccountId, one: UUID, other: UUID
) -> None:
    """Every AI link between the two notes, either way round."""
    await session.execute(
        delete(LinkRow).where(
            LinkRow.owner_id == owner,
            LinkRow.origin == Origin.AI.value,
            or_(
                (LinkRow.from_id == one) & (LinkRow.to_id == other),
                (LinkRow.from_id == other) & (LinkRow.to_id == one),
            ),
        )
    )


async def _restore_links(
    session: AsyncSession, owner: AccountId, old: Answered
) -> None:
    for question in old.questions:
        if question.target_note_id:
            await _unlink(session, owner, question.note_id, question.target_note_id)
    ends = {end for x in old.links for end in (x.from_id, x.to_id)}
    worlds = await worlds_of(session, owner, ends)
    for link in old.links:
        same = worlds.get(link.from_id) == worlds.get(link.to_id)
        if same or link.kind == LinkKind.BASED_ON:
            session.add(link)
    await session.flush()


async def _apply_rejections(session: AsyncSession, owner: AccountId) -> None:
    """Also those made while the new set was being filled."""
    items: set[tuple[UUID, str, str]] = set()
    for decision in await decisions.all_of(session, owner):
        if decision.other_note_id is not None:
            await _unlink(session, owner, decision.note_id, decision.other_note_id)
        elif decision.kind and decision.name:
            items.add((decision.note_id, decision.kind, decision.name))
    entities = {x.id: x for x in await found_repository.all_entities(session, owner)}
    for mention in await found_repository.all_mentions(session, owner):
        entity = entities[mention.entity_id]
        if (mention.note_id, entity.kind, name_key(entity.name)) in items:
            await session.delete(mention)
