"""The shape of the JSON export. Its names are the format: see export.md."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from sonder.graph.service import Decision, GraphArchive
from sonder.library.pdf_schemas import AttachedFile
from sonder.library.schemas import ImageKind
from sonder.notes.service import NotesArchive
from sonder.schedule.service import ArchivedEntry
from sonder.spaces.service import ArchivedTimelineSpace

# Raise it when a change would stop an older reader from loading an export.
FORMAT_VERSION = 1


class Frozen(BaseModel):
    model_config = ConfigDict(frozen=True)


class ArchivedImage(Frozen):
    id: UUID
    note_id: UUID
    content_type: ImageKind
    sha256: str
    created_at: datetime
    # Where it is in the zip. Empty if its file is missing from this computer.
    file: str | None


class ArchivedFile(AttachedFile):
    # Where it is in the zip. Empty if the file is missing from this computer.
    file: str | None


class World(Frozen):
    id: UUID


class Export(Frozen):
    format: Literal["sonder-export"] = "sonder-export"
    format_version: int = FORMAT_VERSION
    exported_at: datetime
    worlds: tuple[World, ...]
    notes: NotesArchive
    graph: GraphArchive
    # What you rejected, so that a rebuild does not bring it back.
    decisions: tuple[Decision, ...] = ()
    images: tuple[ArchivedImage, ...]
    # PDFs kept with notes. Older exports have none.
    files: tuple[ArchivedFile, ...] = ()
    # Older exports have none.
    spaces: tuple[ArchivedTimelineSpace, ...] = ()
    # Older exports have none.
    schedule: tuple[ArchivedEntry, ...] = ()
