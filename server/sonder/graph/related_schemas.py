"""The data about related notes: two notes AI says are about the same thing."""

from uuid import UUID

from pydantic import Field

from sonder.graph.schemas import Frozen
from sonder.notes.service import PrivacyLevel

REASON_LENGTH = 300


class Quoted(Frozen):
    """Words copied from one paragraph."""

    passage_id: UUID
    quote: str = Field(min_length=1)


class NewRelated(Frozen):
    """A note found to be related to the one being read, and why."""

    to_note_id: UUID
    reason: str = Field(min_length=1, max_length=REASON_LENGTH, pattern=r"\S")
    here: Quoted
    there: Quoted


class RelatedNote(Frozen):
    """A related note as the note you are reading sees it.

    `level` is the stricter of the two paragraphs'. The reason was written from
    both, so it is as private as that, and so is where it was compared.
    """

    link_id: UUID
    note_id: UUID
    name: str
    reason: str
    here: Quoted
    there: Quoted
    level: PrivacyLevel


class Compared(Frozen):
    """What a note need not be compared with, and what no longer holds."""

    # Notes already linked to it, or that you said are not related.
    known: frozenset[UUID]
    # Related links whose words have since gone.
    stale: frozenset[UUID]
