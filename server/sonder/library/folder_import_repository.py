"""Reads and writes the folder import's tables, always for one owner."""

from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.library.folder_import_schemas import ImportReport, ImportState
from sonder.library.folder_import_tables import ImportedFileRow, ImportRunRow

# Tells this lock apart from other advisory locks on an account's number.
_LOCK = 319


async def lock_owner(session: AsyncSession, owner: AccountId) -> None:
    """Two uploads at once wait for each other."""
    await session.execute(select(func.pg_advisory_xact_lock(_LOCK, owner)))


async def run_of(session: AsyncSession, owner: AccountId) -> ImportRunRow | None:
    """The last run, locked until the transaction ends."""
    return await session.scalar(
        select(ImportRunRow).where(ImportRunRow.owner_id == owner).with_for_update()
    )


async def last_report(session: AsyncSession, owner: AccountId) -> ImportReport | None:
    found = await session.scalar(
        select(ImportRunRow.report).where(ImportRunRow.owner_id == owner)
    )
    return None if found is None else ImportReport.model_validate(found)


async def start_run(
    session: AsyncSession, owner: AccountId, run_id: UUID, report: ImportReport
) -> None:
    row = await run_of(session, owner) or ImportRunRow(owner_id=owner)
    row.run_id = run_id
    store(row, report)
    session.add(row)


def store(row: ImportRunRow, report: ImportReport) -> None:
    row.state = report.state.value
    row.report = report.model_dump(mode="json")


async def running(session: AsyncSession, owner: AccountId) -> UUID | None:
    return await session.scalar(
        select(ImportRunRow.run_id).where(
            ImportRunRow.owner_id == owner,
            ImportRunRow.state == ImportState.RUNNING.value,
        )
    )


async def by_path(
    session: AsyncSession, owner: AccountId, path_hash: str
) -> ImportedFileRow | None:
    return await session.get(ImportedFileRow, (owner, path_hash))


async def moved_from(
    session: AsyncSession,
    owner: AccountId,
    name_hash: str,
    sha256: str,
    run_id: UUID,
) -> UUID | None:
    """The note of the same file under another folder, from an earlier import."""
    row = ImportedFileRow
    return await session.scalar(
        select(row.note_id)
        .where(
            row.owner_id == owner,
            row.name_hash == name_hash,
            row.sha256 == sha256,
            row.run_id != run_id,
        )
        .limit(1)
    )
