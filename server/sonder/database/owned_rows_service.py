"""Measures and removes every row one account owns, from any module's tables.

It reads the tables from their description, so a new table is covered without
being listed here. A table is owned if it has `owner_id` or `account_id`, or a
link to a table that is owned.
"""

from sqlalchemy import (
    ColumnElement,
    ScalarSelect,
    Table,
    delete,
    func,
    or_,
    select,
    text,
    tuple_,
)
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.database.service import Base

_OWNER_COLUMNS = ("owner_id", "account_id")


def owned_by(table: Table, owner: int) -> ColumnElement[bool] | None:
    """Which of the table's rows are the owner's. None if none can be."""
    for name in _OWNER_COLUMNS:
        if name in table.columns:
            return table.columns[name] == owner
    paths: list[ColumnElement[bool]] = []
    for link in table.foreign_key_constraints:
        parent = link.referred_table
        owned = None if parent is table else owned_by(parent, owner)
        if owned is None:
            continue
        theirs = select(*(element.column for element in link.elements)).where(owned)
        own = tuple_(*(element.parent for element in link.elements))
        paths.append(own.in_(theirs))
    return or_(*paths) if paths else None


async def owned_bytes(session: AsyncSession, owner: int, *, skip: set[str]) -> int:
    """What the owner's rows take up, but for the tables named."""
    sizes: list[ScalarSelect[int]] = []
    for table in Base.metadata.sorted_tables:
        owned = owned_by(table, owner)
        if owned is None or table.name in skip:
            continue
        size = func.sum(func.pg_column_size(table.table_valued()))
        query = select(func.coalesce(size, 0)).select_from(table).where(owned)
        sizes.append(query.scalar_subquery())
    # One trip for all of them.
    row = (await session.execute(select(*sizes))).one()
    return sum(int(size) for size in row)


async def remove_owned_rows(session: AsyncSession, owner: int) -> None:
    """Rows that point at others go first. The account itself is not one."""
    for table in reversed(Base.metadata.sorted_tables):
        owned = owned_by(table, owner)
        if owned is not None:
            await session.execute(delete(table).where(owned))


async def remove_jobs(session: AsyncSession, owner: int) -> None:
    """The job queue's record of the owner's work. A running job is left."""
    await session.execute(
        text(
            "DELETE FROM procrastinate_jobs WHERE status <> 'doing' "
            "AND (args ->> 'owner_id' = :owner OR args ->> 'owner' = :owner)"
        ),
        {"owner": str(owner)},
    )
