"""Reading every note again into a second set of AI results. See rebuild.md."""

from datetime import timedelta
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.ai_gateway.service import AccountModels, Place
from sonder.database.service import Database
from sonder.extraction import rebuild_progress
from sonder.extraction.rebuild_estimate import RebuildEstimates
from sonder.extraction.rebuild_schemas import (
    REBUILD_JOB,
    AlreadyRebuildingError,
    Choice,
    CloudOption,
    LocalOption,
    NotReadyError,
    RebuildError,
    RebuildOptions,
    RebuildState,
    RebuildStatus,
    StepKey,
    StepTiming,
)
from sonder.extraction.rebuild_steps import RebuildSteps
from sonder.extraction.rebuild_tables import RebuildRow
from sonder.extraction.relating import TASK as RELATE_TASK
from sonder.extraction.schemas import Status
from sonder.extraction.wanting import Wish, want
from sonder.graph.comparison_service import Comparison, Comparisons
from sonder.graph.result_set_service import ResultSets

__all__ = [
    "REBUILD_JOB",
    "AlreadyRebuildingError",
    "Choice",
    "CloudOption",
    "Comparison",
    "LocalOption",
    "NotReadyError",
    "RebuildError",
    "RebuildEstimates",
    "RebuildOptions",
    "RebuildState",
    "RebuildStatus",
    "RebuildSteps",
    "Rebuilds",
    "StepKey",
    "StepTiming",
]

# The jobs whose results are in a set.
_IN_A_SET = ("read_and_link", RELATE_TASK)


class Rebuilds:
    """Every method takes the owner, but `resume`."""

    def __init__(self, database: Database, models: AccountModels) -> None:
        self._database = database
        self._models = models
        self._sets = ResultSets(database)
        self._comparisons = Comparisons(database)

    async def start(self, owner: AccountId, choice: Choice) -> None:
        """Raises AlreadyRebuildingError, or a GatewayError without a key."""
        await self._models.choosing(Place(choice.value)).gateway(owner)
        set_id = await self._sets.start(owner)
        added = insert(RebuildRow).values(
            owner_id=owner,
            set_id=set_id,
            choice=choice.value,
            state=RebuildState.READING.value,
            ticket=0,
            attempts=0,
        )
        async with self._database.transaction() as session:
            # Cancelled in the moment since the set was made: the cancel stands.
            if not await self._sets.hold(session, owner, set_id):
                return
            new = await session.scalar(
                added.on_conflict_do_nothing().returning(RebuildRow.owner_id)
            )
            row = await rebuild_progress.locked(session, owner)
            if new is None or row is None:
                raise AlreadyRebuildingError
            await rebuild_progress.schedule(session, row)

    async def status(self, owner: AccountId) -> RebuildStatus:
        async with self._database.transaction() as session:
            row = await session.scalar(
                select(RebuildRow).where(RebuildRow.owner_id == owner)
            )
            if row is None:
                return RebuildStatus(state=RebuildState.NONE)
            progress = await rebuild_progress.of(session, owner, row.set_id)
        state = RebuildState(row.state)
        # What was written since is read after accepting.
        waiting = 0 if state is RebuildState.READY else len(progress.waiting)
        return RebuildStatus(
            state=state,
            choice=Choice(row.choice),
            done=progress.total - waiting,
            total=progress.total,
            failed=progress.failed,
        )

    async def go_on(self, owner: AccountId) -> None:
        """Try again now, after a stop or a pause. Otherwise it does nothing."""
        held = (RebuildState.STOPPED.value, RebuildState.PAUSED_LIMIT.value)
        async with self._database.transaction() as session:
            row = await rebuild_progress.locked(session, owner)
            if row is None or row.state not in held:
                return
            row.state = RebuildState.READING.value
            row.attempts = 0
            await rebuild_progress.schedule(session, row)

    async def discard(self, owner: AccountId) -> None:
        """Keep the current results, at any moment. They were never touched."""
        if set_id := await self._sets.new_set(owner):
            await self._sets.discard(owner, set_id)

    async def compare(self, owner: AccountId) -> Comparison:
        """Raises NotReadyError."""
        return await self._comparisons.of(owner, await self._ready(owner))

    async def accept(self, owner: AccountId) -> None:
        """Use the new results, with your decisions. Raises NotReadyError.

        Notes written or not read since are queued to be read as usual.
        """
        set_id = await self._ready(owner)

        async def queue_the_rest(session: AsyncSession) -> None:
            again = (Status.DONE, Status.FAILED, Status.CANCELLED)
            for note_id in await rebuild_progress.not_read(session, owner, set_id):
                wish = Wish(owner, note_id, timedelta(), again)
                await want(session, wish, _IN_A_SET)

        await self._sets.make_current(owner, set_id, queue_the_rest)

    async def resume(self) -> None:
        """Queue every unfinished rebuild again, in case a crash lost its turn."""
        async with self._database.transaction() as session:
            for row in await rebuild_progress.unfinished(session):
                await rebuild_progress.schedule(session, row)

    async def _ready(self, owner: AccountId) -> UUID:
        async with self._database.transaction() as session:
            row = await rebuild_progress.locked(session, owner)
            if row is None or row.state != RebuildState.READY.value:
                raise NotReadyError
            return row.set_id
