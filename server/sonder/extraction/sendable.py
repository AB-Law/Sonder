"""Picks the paragraphs of a note that an AI may be given."""

from uuid import UUID

from sonder.accounts.service import AccountId
from sonder.notes.service import NoteReferences, Paragraph, PrivacyLevel


async def sendable(
    references: NoteReferences,
    owner: AccountId,
    note_id: UUID,
    paragraphs: tuple[Paragraph, ...],
) -> tuple[Paragraph, ...]:
    """Those with words that AI may read. "No AI" ones are never sent."""
    written = [p for p in paragraphs if p.text.strip()]
    levels = await references.paragraph_privacy(
        owner, [(note_id, p.id) for p in written]
    )
    return tuple(
        p
        for p in written
        if levels.get((note_id, p.id), PrivacyLevel.NO_AI) != PrivacyLevel.NO_AI
    )
