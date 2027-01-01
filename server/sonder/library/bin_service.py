"""The bin: a deleted note is kept for a while, and can be put back.

The note is removed from the app just as a deletion for good removes it, so
nothing else can read it. The bin keeps what is needed to write it back.
"""

from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.graph.service import put_links_back, read_links_for_bin
from sonder.library import bin_repository
from sonder.library.bin_schemas import (
    BINNED_DAYS,
    BinList,
    BinnedSummary,
    Restored,
    Snapshot,
)
from sonder.library.bin_tables import BinnedNoteRow
from sonder.library.deletion import remove_note
from sonder.library.pdf_tables import AttachedFileRow
from sonder.library.tables import ImageRow
from sonder.notes.service import (
    NoteNotFoundError,
    NoteReferences,
    lock_for_deletion,
    put_back,
    read_for_bin,
)
from sonder.spaces.service import (
    LinkedOutside,
    put_places_back,
    read_places_for_bin,
)


class Bin:
    """Every method takes the owner, and sees only that account's notes."""

    def __init__(self, database: Database, linked_outside: LinkedOutside) -> None:
        self._database = database
        self._notes = NoteReferences(database)
        self._linked_outside = linked_outside

    async def all(self, owner: AccountId) -> BinList:
        """Newest first. What has been there too long goes first."""
        async with self._database.transaction() as session:
            await _purge(session, owner)
            rows = await bin_repository.newest_first(session, owner)
            notes = tuple(
                BinnedSummary(id=row.note_id, name=row.name, deleted_at=row.deleted_at)
                for row in rows
            )
        return BinList(notes=notes)

    async def put(self, owner: AccountId, note_id: UUID) -> None:
        """Delete a note so that it can be restored. A repeat changes nothing."""
        name = await self._name(owner, note_id)
        async with self._database.transaction() as session:
            if not await lock_for_deletion(session, owner, note_id):
                return
            # All that is read here, before removing it takes it away.
            text = await read_for_bin(session, owner, note_id)
            links = await read_links_for_bin(session, owner, note_id)
            places = await read_places_for_bin(session, owner, note_id)
            images, files = await remove_note(session, owner, note_id)
            snapshot = Snapshot(
                text=text, links=links, places=places, images=images, files=files
            )
            session.add(
                BinnedNoteRow(
                    owner_id=owner,
                    note_id=note_id,
                    name=name,
                    snapshot=snapshot.model_dump(mode="json"),
                )
            )
            await _purge(session, owner)

    async def restore(self, owner: AccountId, note_id: UUID) -> Restored:
        async with self._database.transaction() as session:
            row = await bin_repository.locked(session, owner, note_id)
            if row is None:
                raise NoteNotFoundError(note_id)
            snapshot = Snapshot.model_validate(row.snapshot)
            day_taken = await put_back(session, owner, snapshot.text)
            await put_places_back(
                session, owner, note_id, snapshot.places, self._linked_outside
            )
            await _add_files(session, owner, note_id, snapshot)
            await put_links_back(session, owner, note_id, snapshot.links)
            await bin_repository.forget(session, row)
        return Restored(day_taken=day_taken)

    async def destroy(self, owner: AccountId, note_id: UUID) -> None:
        """For good. Nothing happens if it is not in the bin."""
        async with self._database.transaction() as session:
            await bin_repository.destroy(session, owner, note_id)

    async def _name(self, owner: AccountId, note_id: UUID) -> str:
        days = await self._notes.journal_titles(owner, [note_id])
        if note_id in days:
            return days[note_id]
        return (await self._notes.names(owner, [note_id])).get(note_id, "")


async def _purge(session: AsyncSession, owner: AccountId) -> None:
    limit = datetime.now(UTC) - timedelta(days=BINNED_DAYS)
    for row in await bin_repository.older_than(session, owner, limit):
        await bin_repository.discard(session, row)


async def _add_files(
    session: AsyncSession, owner: AccountId, note_id: UUID, snapshot: Snapshot
) -> None:
    session.add_all(
        ImageRow(owner_id=owner, note_id=note_id, **image.model_dump())
        for image in snapshot.images
    )
    session.add_all(
        AttachedFileRow(owner_id=owner, note_id=note_id, **file.model_dump())
        for file in snapshot.files
    )
    await session.flush()
