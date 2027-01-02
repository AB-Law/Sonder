"""What the bin keeps of a note, and what it says about it."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from sonder.graph.service import BinnedLink
from sonder.notes.service import BinnedText
from sonder.spaces.service import BinnedPlace

# How long a note stays in the bin.
BINNED_DAYS = 30


class Frozen(BaseModel):
    model_config = ConfigDict(frozen=True)


class KeptImage(Frozen):
    id: UUID
    content_type: str
    sha256: str
    created_at: datetime


class KeptFile(Frozen):
    id: UUID
    name: str
    sha256: str
    created_at: datetime


class Snapshot(Frozen):
    text: BinnedText
    links: tuple[BinnedLink, ...]
    places: tuple[BinnedPlace, ...]
    images: tuple[KeptImage, ...]
    files: tuple[KeptFile, ...]


class BinnedSummary(Frozen):
    id: UUID
    name: str
    deleted_at: datetime


class BinList(Frozen):
    notes: tuple[BinnedSummary, ...]
    # After this many days a note is deleted for good.
    kept_days: int = BINNED_DAYS


class Restored(Frozen):
    # Its journal day has another page by now, so it is an ordinary note.
    day_taken: bool
