"""Why AI asks: the model's sentence, and the paragraphs it was made from.

The sentence can repeat what those paragraphs say, so it is shown only while all
of them read as they did, and it is deleted with any of their notes.
"""

from collections.abc import Sequence
from hashlib import sha256
from uuid import UUID

from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.graph.schemas import Frozen
from sonder.graph.suggestion_tables import SuggestionRow
from sonder.notes.service import ParagraphKey

REASON_LENGTH = 300


class ReasonSource(Frozen):
    """One paragraph a reason was made from, and a digest of its words then."""

    note_id: UUID
    passage_id: UUID
    digest: str

    @property
    def key(self) -> ParagraphKey:
        return self.note_id, self.passage_id


class Reason(Frozen):
    words: str
    sources: tuple[ReasonSource, ...]


def _digest(text: str) -> str:
    return sha256(text.encode()).hexdigest()


def stamp(
    words: str, keys: Sequence[ParagraphKey], texts: dict[ParagraphKey, str]
) -> Reason | None:
    """None if there is nothing to say, or a paragraph has gone already."""
    short = " ".join(words.split())[:REASON_LENGTH]
    if not short or not keys or any(key not in texts for key in keys):
        return None
    sources = tuple(
        ReasonSource(
            note_id=note, passage_id=passage, digest=_digest(texts[note, passage])
        )
        for note, passage in keys
    )
    return Reason(words=short, sources=sources)


def stored(row: SuggestionRow) -> Reason | None:
    if row.reason is None or row.reason_sources is None:
        return None
    return Reason(
        words=row.reason,
        sources=tuple(ReasonSource.model_validate(x) for x in row.reason_sources),
    )


def put(row: SuggestionRow, reason: Reason | None) -> None:
    row.reason = reason.words if reason else None
    row.reason_sources = (
        [x.model_dump(mode="json") for x in reason.sources] if reason else None
    )


def still_said(
    reason: Reason | None,
    texts: dict[ParagraphKey, str],
    worlds: dict[UUID, UUID],
    world: UUID,
) -> str | None:
    """The words, unless a paragraph changed, went, or moved to another world."""
    if reason is None:
        return None
    for source in reason.sources:
        text = texts.get(source.key)
        if text is None or _digest(text) != source.digest:
            return None
        if worlds.get(source.note_id) != world:
            return None
    return reason.words


async def forget_from(session: AsyncSession, owner: AccountId, note_id: UUID) -> None:
    """Deletes every reason that was made from a paragraph of this note."""
    await session.execute(
        update(SuggestionRow)
        .where(
            SuggestionRow.owner_id == owner,
            SuggestionRow.reason_sources.contains([{"note_id": str(note_id)}]),
        )
        .values(reason=None, reason_sources=None)
    )
