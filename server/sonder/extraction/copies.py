"""Keeps the copies that `CopyTask`s make in step with the notes."""

from collections.abc import Collection
from datetime import timedelta
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.extraction import repository
from sonder.extraction.schemas import CopyTask, NoteTask, Status, Withdraws
from sonder.extraction.wanting import Wish, want
from sonder.notes.service import PrivacyLevel, current_note, every_note_id


async def withdraw_forbidden(
    session: AsyncSession,
    owner: AccountId,
    note_id: UUID,
    tasks: Collection[NoteTask],
) -> None:
    """Remove what was kept of a note that is now marked "no AI"."""
    note = await current_note(session, owner, note_id)
    if note is None or note.level is not PrivacyLevel.NO_AI:
        return
    for task in tasks:
        if not isinstance(task, Withdraws):
            continue
        await task.withdraw(session, owner, note_id)
        # So that the copy is made again if AI is allowed again.
        if row := await repository.lock_job(session, owner, note_id, task.name):
            row.status = Status.CANCELLED.value


async def catch_up(
    database: Database, owner: AccountId, tasks: Collection[NoteTask]
) -> None:
    """Queue the copies that are missing or out of date."""
    for task in tasks:
        if not isinstance(task, CopyTask):
            continue
        outdated = frozenset(await task.outdated(owner))
        async with database.transaction() as session:
            note_ids = await every_note_id(session, owner)
        for note_id in note_ids:
            again = (Status.CANCELLED,)
            if note_id in outdated:
                again = (Status.CANCELLED, Status.DONE, Status.FAILED)
            wish = Wish(owner, note_id, timedelta(), again)
            # One at a time, so no save waits for the whole library.
            async with database.transaction() as session:
                await want(session, wish, [task.name])
