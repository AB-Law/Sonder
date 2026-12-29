"""A copy of a note: a new note with the same text, type and values.

The copy starts its own history at the latest text. It is never less private
than the note it comes from. It is in no space, tag or collection, and the
caller moves it to the world it belongs in.
"""

from collections.abc import Mapping
from uuid import UUID, uuid4

from pydantic import JsonValue
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.notes import (
    privacy_levels,
    privacy_repository,
    repository,
    type_repository,
)
from sonder.notes.paragraphs import paragraphs_in
from sonder.notes.privacy_levels import ParagraphKey
from sonder.notes.privacy_schemas import PrivacyLevel, PrivacySetting, PrivacyState
from sonder.notes.schemas import Content, NewNote, NoteNotFoundError
from sonder.notes.versions import create_in


async def copy_note(
    session: AsyncSession,
    owner: AccountId,
    note_id: UUID,
    copies: Mapping[UUID, UUID],
) -> frozenset[ParagraphKey]:
    """Make the copy of `note_id` that `copies` names, and say its paragraphs.

    A link in the text to another note being copied now points at its copy.
    The caller locks the note first.
    """
    latest = await repository.latest_version(session, owner, note_id)
    if latest is None:
        raise NoteNotFoundError(note_id)
    new_id = copies[note_id]
    content = _retargeted_document(latest.content, copies)
    new = NewNote(note_id=new_id, version_id=uuid4(), content=content)
    await create_in(session, owner, new)
    await _copy_properties(session, owner, note_id, new_id)
    await _copy_privacy(session, owner, note_id, new_id)
    return frozenset((new_id, paragraph.id) for paragraph in paragraphs_in(content))


def _retargeted_document(content: Content, copies: Mapping[UUID, UUID]) -> Content:
    return {key: _retargeted(value, copies) for key, value in content.items()}


def _retargeted(value: JsonValue, copies: Mapping[UUID, UUID]) -> JsonValue:
    """Every `noteId` of a copied note, at any depth, becomes its copy's."""
    if isinstance(value, list):
        return [_retargeted(item, copies) for item in value]
    if not isinstance(value, dict):
        return value
    changed = {key: _retargeted(item, copies) for key, item in value.items()}
    target = changed.get("noteId")
    for old, new in copies.items():
        if target == str(old):
            changed["noteId"] = str(new)
    return changed


async def _copy_properties(
    session: AsyncSession, owner: AccountId, note_id: UUID, new_id: UUID
) -> None:
    type_id = await type_repository.type_of_note(session, owner, note_id)
    if type_id is None:
        return
    await type_repository.set_type_of_note(session, owner, new_id, type_id)
    values = await type_repository.values_of_note(session, owner, note_id, type_id)
    for field_id, value in values.items():
        await type_repository.set_value(session, new_id, field_id, value)


async def _copy_privacy(
    session: AsyncSession, owner: AccountId, note_id: UUID, new_id: UUID
) -> None:
    state = (await privacy_levels.states(session, owner, [note_id]))[note_id]
    await privacy_repository.store(session, owner, new_id, _kept(state))


def _kept(state: PrivacyState) -> PrivacySetting:
    """A journal page is private for where it lives, which its copy does not."""
    if state.setting is not PrivacySetting.DEFAULT:
        return state.setting
    if state.level is PrivacyLevel.LOCAL_ONLY:
        return PrivacySetting.LOCAL_ONLY
    return PrivacySetting.DEFAULT
