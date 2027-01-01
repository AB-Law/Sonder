"""The two sets of AI results: start a new one, throw it away, or switch to it."""

from collections.abc import Awaitable, Callable
from uuid import UUID, uuid4

from sqlalchemy import delete, select, text, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.graph.found_tables import EntityRow, MentionRow
from sonder.graph.replay import remember, replay
from sonder.graph.result_sets import (
    InResultSet,
    ResultSetRow,
    in_every_set,
    working_in,
)
from sonder.graph.schemas import LinkKind, Origin
from sonder.graph.suggestion_tables import SuggestionRow
from sonder.graph.tables import LinkRow
from sonder.notes.service import worlds_of

__all__ = ["NoSuchResultSetError", "ResultSets", "switch", "working_in"]

# Readers go on; your answers wait the moment the switch takes, so none is lost.
_HOLD_WRITES = text(
    "LOCK TABLE link, entity, mention, suggestion, decision IN EXCLUSIVE MODE"
)

# Runs in the switch's own transaction, before anything changes.
First = Callable[[AsyncSession], Awaitable[None]]


class NoSuchResultSetError(Exception):
    """The owner has no new set with this ID."""


class ResultSets:
    """Every method takes the owner, and sees that owner's sets only."""

    def __init__(self, database: Database) -> None:
        self._database = database

    async def new_set(self, owner: AccountId) -> UUID | None:
        """The new set being filled, if there is one."""
        async with self._database.transaction() as session:
            return await session.scalar(
                select(ResultSetRow.id).where(ResultSetRow.owner_id == owner)
            )

    async def start(self, owner: AccountId) -> UUID:
        """An empty new set, or the one already there, so a restart can go on."""
        async with self._database.transaction() as session:
            added = insert(ResultSetRow).values(id=uuid4(), owner_id=owner)
            await session.execute(added.on_conflict_do_nothing())
            found = await session.scalars(
                select(ResultSetRow.id).where(ResultSetRow.owner_id == owner)
            )
            return found.one()

    async def hold(self, session: AsyncSession, owner: AccountId, set_id: UUID) -> bool:
        """Keeps the new set from being thrown away until the transaction ends.

        False if it is already gone.
        """
        found = await session.scalar(
            select(ResultSetRow.id)
            .where(ResultSetRow.owner_id == owner, ResultSetRow.id == set_id)
            .with_for_update(read=True, key_share=True)
        )
        return found is not None

    async def discard(self, owner: AccountId, set_id: UUID) -> None:
        """Throw the new set away. The current one is not touched.

        Throwing away one that is already gone changes nothing.
        """
        async with self._database.transaction() as session:
            await session.execute(
                delete(ResultSetRow).where(
                    ResultSetRow.owner_id == owner, ResultSetRow.id == set_id
                )
            )

    async def make_current(
        self, owner: AccountId, set_id: UUID, first: First | None = None
    ) -> None:
        """Replace the current set with this one. Raises NoSuchResultSetError.

        Your approvals, rejections and merges are replayed on the new set, in
        one transaction: see replay.py. Links you made are in no set, and stay.
        """
        async with self._database.transaction() as session:
            if first is not None:
                await first(session)
            await switch(session, self._database, owner, set_id)


async def switch(
    session: AsyncSession, database: Database, owner: AccountId, set_id: UUID
) -> None:
    """`make_current`, in a transaction the caller commits or rolls back."""
    await session.execute(_HOLD_WRITES)
    locked = await session.scalar(
        select(ResultSetRow.id)
        .where(ResultSetRow.owner_id == owner, ResultSetRow.id == set_id)
        .with_for_update()
    )
    if locked is None:
        raise NoSuchResultSetError(set_id)
    with in_every_set():
        yours = await remember(session, database, owner)
        await _drop_current(session, owner)
        await _drop_repeated_links(session, owner, set_id)
        await _drop_links_across_worlds(session, owner, set_id)
        await _promote(session, owner, set_id)
        await replay(session, database, owner, yours)


async def _drop_current(session: AsyncSession, owner: AccountId) -> None:
    await session.execute(
        delete(LinkRow).where(
            LinkRow.owner_id == owner,
            LinkRow.set_id.is_(None),
            LinkRow.origin == Origin.AI,
        )
    )
    # An item's mentions and questions go before it.
    for table in (SuggestionRow, MentionRow, EntityRow):
        await session.execute(
            delete(table).where(table.owner_id == owner, table.set_id.is_(None))
        )


async def _drop_repeated_links(
    session: AsyncSession, owner: AccountId, set_id: UUID
) -> None:
    """AI does not repeat a link you made while the set was being filled."""
    yours = aliased(LinkRow)
    repeated = (
        select(yours.id)
        .where(
            yours.owner_id == owner,
            yours.origin == Origin.YOU,
            ((yours.from_id == LinkRow.from_id) & (yours.to_id == LinkRow.to_id))
            | ((yours.from_id == LinkRow.to_id) & (yours.to_id == LinkRow.from_id)),
        )
        .exists()
    )
    await session.execute(
        delete(LinkRow).where(
            LinkRow.owner_id == owner, LinkRow.set_id == set_id, repeated
        )
    )


async def _drop_links_across_worlds(
    session: AsyncSession, owner: AccountId, set_id: UUID
) -> None:
    """A note can move to another world while the set waits."""
    links = await session.scalars(
        select(LinkRow).where(
            LinkRow.owner_id == owner,
            LinkRow.set_id == set_id,
            LinkRow.kind != LinkKind.BASED_ON,
        )
    )
    found = links.all()
    ends = {end for row in found for end in (row.from_id, row.to_id)}
    worlds = await worlds_of(session, owner, ends)
    for row in found:
        if worlds.get(row.from_id) != worlds.get(row.to_id):
            await session.delete(row)
    await session.flush()


async def _promote(session: AsyncSession, owner: AccountId, set_id: UUID) -> None:
    tables: tuple[type[InResultSet], ...] = (
        LinkRow,
        EntityRow,
        MentionRow,
        SuggestionRow,
    )
    for table in tables:
        await session.execute(
            update(table).where(table.set_id == set_id).values(set_id=None)
        )
    # Its rows have left it, so this takes nothing with it.
    await session.execute(
        delete(ResultSetRow).where(
            ResultSetRow.owner_id == owner, ResultSetRow.id == set_id
        )
    )
