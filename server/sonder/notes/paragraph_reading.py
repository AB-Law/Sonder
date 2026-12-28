"""Reads paragraphs together with who may read them, for the AI gateway.

Both come from one snapshot, so a save made in between cannot pair old words
with the level of new ones.
"""

from collections.abc import Collection

from sqlalchemy import select, tuple_
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.notes import privacy_levels
from sonder.notes.privacy_levels import ParagraphKey
from sonder.notes.privacy_schemas import PrivacyLevel
from sonder.notes.schemas import Frozen
from sonder.notes.tables import ObjectRow, PassageRow


class ReadableParagraph(Frozen):
    """The words of one paragraph, and which models may read them."""

    text: str
    level: PrivacyLevel


async def readable_paragraphs(
    database: Database, owner: AccountId, keys: Collection[ParagraphKey]
) -> dict[ParagraphKey, ReadableParagraph]:
    """Each paragraph still in one of the owner's notes. Others are left out."""
    async with database.snapshot() as session:
        levels = await privacy_levels.paragraph_levels(session, owner, keys)
        texts = await _texts(session, owner, levels.keys())
    return {
        key: ReadableParagraph(text=text, level=levels[key])
        for key, text in texts.items()
    }


async def _texts(
    session: AsyncSession, owner: AccountId, keys: Collection[ParagraphKey]
) -> dict[ParagraphKey, str]:
    rows = await session.execute(
        select(PassageRow.object_id, PassageRow.id, PassageRow.text)
        .join(ObjectRow, ObjectRow.id == PassageRow.object_id)
        .where(
            ObjectRow.owner_id == owner,
            tuple_(PassageRow.object_id, PassageRow.id).in_(keys),
            PassageRow.position.is_not(None),
        )
    )
    return {(note_id, key): text for note_id, key, text in rows}
