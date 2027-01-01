"""Works out who may read notes and paragraphs, inside the caller's transaction.

A paragraph with an @ link holds the other note's name, so it is at least as
private as that note. A name can itself hold a link, so links are followed.
"""

from collections.abc import Collection
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.notes import daily_repository, inbox_repository, privacy_repository
from sonder.notes.paragraphs import LinkedNotes, linked_notes, name_links
from sonder.notes.privacy_rules import note_level, strictest
from sonder.notes.privacy_schemas import NoteHome, PrivacyLevel, PrivacyState
from sonder.notes.schemas import Content

# A note ID and the ID of one of its paragraphs.
ParagraphKey = tuple[UUID, UUID]


async def states(
    session: AsyncSession, owner: AccountId, note_ids: Collection[UUID]
) -> dict[UUID, PrivacyState]:
    """Each of these notes that the owner has. Others are left out."""
    settings = await privacy_repository.settings_of(session, owner, note_ids)
    ids = frozenset(settings)
    private = await daily_repository.journal_notes(session, owner, ids)
    private |= await inbox_repository.inbox_notes(session, owner, ids)
    return {
        note_id: PrivacyState(
            setting=setting,
            level=note_level(setting, journal_or_inbox=note_id in private),
        )
        for note_id, setting in settings.items()
    }


async def paragraph_levels(
    session: AsyncSession, owner: AccountId, keys: Collection[ParagraphKey]
) -> dict[ParagraphKey, PrivacyLevel]:
    """Each paragraph still in one of the owner's notes."""
    note_ids = {note_id for note_id, _ in keys}
    own = await states(session, owner, note_ids)
    contents = await privacy_repository.latest_contents(session, owner, note_ids)
    links = {note_id: linked_notes(content) for note_id, content in contents.items()}
    wanted = {
        (note_id, key): links[note_id][key]
        for note_id, key in keys
        if key in links.get(note_id, {})
    }
    targets = frozenset[UUID | None]().union(*wanted.values())
    reached = await _reached(session, owner, targets)
    return {
        key: strictest([own[key[0]].level, *_carried(direct, reached)])
        for key, direct in wanted.items()
    }


async def held_back(
    session: AsyncSession, owner: AccountId, note_id: UUID, level: PrivacyLevel
) -> tuple[UUID, ...]:
    """The paragraphs of a note that are more private than its level."""
    contents = await privacy_repository.latest_contents(session, owner, [note_id])
    keys = [(note_id, key) for key in linked_notes(contents.get(note_id, {}))]
    levels = await paragraph_levels(session, owner, keys)
    # One that went since its text was read has no level, and counts as held back.
    return tuple(key for _, key in keys if levels.get((note_id, key)) is not level)


async def place(session: AsyncSession, owner: AccountId, note_id: UUID) -> NoteHome:
    ids = frozenset({note_id})
    if await daily_repository.journal_notes(session, owner, ids):
        return NoteHome.JOURNAL
    if await inbox_repository.inbox_notes(session, owner, ids):
        return NoteHome.INBOX
    return NoteHome.NOTE


# For each linked note: its level, and the links in its name.
_Reached = dict[UUID, tuple[PrivacyLevel, LinkedNotes]]


async def _reached(
    session: AsyncSession, owner: AccountId, targets: LinkedNotes
) -> _Reached:
    found: _Reached = {}
    waiting = {target for target in targets if target is not None}
    seen: set[UUID] = set()
    while waiting:
        seen |= waiting
        levels = await states(session, owner, waiting)
        contents: dict[UUID, Content] = await privacy_repository.latest_contents(
            session, owner, waiting
        )
        for note_id, content in contents.items():
            found[note_id] = (levels[note_id].level, name_links(content))
        waiting = {
            target
            for note_id in contents
            for target in found[note_id][1]
            if target is not None and target not in seen
        }
    return found


def _carried(direct: LinkedNotes, reached: _Reached) -> list[PrivacyLevel]:
    """The levels of every note whose name these links bring in.

    A link to a note that is gone, or to nothing readable, counts as private:
    there is no longer a way to tell how private its name is.
    """
    waiting = list(direct)
    seen: set[UUID | None] = set()
    levels: list[PrivacyLevel] = []
    while waiting:
        target = waiting.pop()
        if target in seen:
            continue
        seen.add(target)
        if target is None or target not in reached:
            levels.append(PrivacyLevel.LOCAL_ONLY)
            continue
        level, further = reached[target]
        levels.append(level)
        waiting.extend(further)
    return levels
