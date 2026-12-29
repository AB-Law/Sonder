"""Carries your approvals, rejections and merges over to a new set of results.

Called by the switch in result_set_service.py, inside its transaction:
`remember` before the current set goes, `replay` once the new one has taken its
place.
"""

from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.graph import found_repository
from sonder.graph.replay_answers import Answered, remember_answers, replay_answers
from sonder.graph.replay_items import Decided, remember_items, replay_items


@dataclass(frozen=True)
class Yours:
    """What you decided about the current set, held while it is replaced."""

    items: Decided
    answers: Answered


async def remember(
    session: AsyncSession, database: Database, owner: AccountId
) -> Yours:
    """Only the current set is read."""
    items = await remember_items(session, database, owner)
    answers = await remember_answers(session, owner)
    # The rows go and come back under the same IDs, so none must stay loaded.
    session.expunge_all()
    return Yours(items=items, answers=answers)


async def replay(
    session: AsyncSession, database: Database, owner: AccountId, yours: Yours
) -> None:
    moved = await replay_items(session, owner, yours.items)
    await replay_answers(session, database, owner, yours.answers, moved)
    await session.flush()
    await found_repository.drop_unmentioned(session, owner)
