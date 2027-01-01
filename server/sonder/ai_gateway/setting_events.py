"""Tells the worker that what reads a note's meaning may have changed."""

from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.database.service import Job, queue_job

SEARCH_CHANGED_JOB = "search_model_changed"


async def announce_search_change(session: AsyncSession, owner: AccountId) -> None:
    """Committed with the change, or not at all."""
    arguments = {"owner_id": str(owner)}
    await queue_job(session, Job(SEARCH_CHANGED_JOB, arguments, lock=f"notes:{owner}"))
