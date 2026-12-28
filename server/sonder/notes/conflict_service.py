"""Finds two versions of a note that need a choice, and records it."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.notes import conflict_repository, repository
from sonder.notes.conflict_schemas import Choice, Conflict, ConflictChangedError
from sonder.notes.paragraphs import paragraphs_in
from sonder.notes.schemas import Change, NoteNotFoundError, Version
from sonder.notes.tables import ObjectVersionRow
from sonder.notes.versions import add_version, announce, new_row, to_version


class Conflicts:
    """Every method takes the owner, and sees only that account's notes.

    Nothing is removed by a choice: both texts stay in the history.
    """

    def __init__(self, database: Database) -> None:
        self._database = database

    async def waiting(self, owner: AccountId, note_id: UUID) -> Conflict | None:
        """The next pair to choose between, or None."""
        async with self._database.transaction() as session:
            latest = await _latest(session, owner, note_id)
            other = await conflict_repository.side_version(session, owner, latest)
            if other is None:
                return None
            return Conflict(latest=to_version(latest), other=to_version(other))

    async def choose(self, owner: AccountId, choice: Choice) -> Version:
        """The note's latest version once the choice is made.

        The same choice sent again changes nothing.
        """
        async with self._database.transaction() as session:
            if not await repository.lock_note(session, owner, choice.note_id):
                raise NoteNotFoundError(choice.note_id)
            latest = await _latest(session, owner, choice.note_id)
            if await conflict_repository.is_chosen(
                session, owner, choice.note_id, choice.other_id
            ):
                return await _chosen_before(session, owner, choice, latest)
            other = await _still_waiting(session, owner, choice, latest)
            if choice.keep_id == other.id:
                latest = await _save_again(session, owner, choice, other)
            conflict_repository.record(session, choice.note_id, other.id)
            return to_version(latest)


async def _latest(
    session: AsyncSession, owner: AccountId, note_id: UUID
) -> ObjectVersionRow:
    latest = await repository.latest_version(session, owner, note_id)
    if latest is None:
        raise NoteNotFoundError(note_id)
    return latest


async def _still_waiting(
    session: AsyncSession,
    owner: AccountId,
    choice: Choice,
    latest: ObjectVersionRow,
) -> ObjectVersionRow:
    """The other version, if the two are still the ones that need a choice."""
    other = await conflict_repository.side_version(session, owner, latest)
    if (
        latest.id != choice.latest_id
        or other is None
        or other.id != choice.other_id
        or choice.keep_id not in (latest.id, other.id)
    ):
        raise ConflictChangedError
    return other


async def _save_again(
    session: AsyncSession,
    owner: AccountId,
    choice: Choice,
    other: ObjectVersionRow,
) -> ObjectVersionRow:
    """Keeping the other text makes it the newest, as a restore does."""
    change = Change(
        note_id=choice.note_id,
        version_id=choice.version_id,
        based_on_id=choice.latest_id,
        content=other.content,
    )
    latest = await _latest(session, owner, choice.note_id)
    row = new_row(change, number=latest.number + 1, based_on_id=latest.id)
    await add_version(session, row)
    await repository.update_passages(session, owner, row, paragraphs_in(row.content))
    await announce(session, owner, row)
    return row


async def _chosen_before(
    session: AsyncSession,
    owner: AccountId,
    choice: Choice,
    latest: ObjectVersionRow,
) -> Version:
    """Answers a repeat. A different choice made elsewhere is refused."""
    if choice.keep_id == choice.latest_id == latest.id:
        return to_version(latest)
    saved = await repository.version_by_id(session, owner, choice.version_id)
    if (
        choice.keep_id == choice.other_id
        and saved is not None
        and saved.object_id == choice.note_id
        and saved.based_on_id == choice.latest_id
    ):
        return to_version(saved)
    raise ConflictChangedError
