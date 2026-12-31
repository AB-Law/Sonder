"""What the import of a folder reports, and why it refuses a zip.

No message repeats anything from a file, which holds the person's writing.
"""

from datetime import date, datetime
from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, ConfigDict

# The name of the job that does the import.
FOLDER_IMPORT_JOB = "library.import_folder"

_MEGABYTE = 1024 * 1024
MAX_ZIP_BYTES = 500 * _MEGABYTE
# What all the files in the zip add up to once unpacked.
MAX_UNPACKED_BYTES = 2048 * _MEGABYTE
MAX_FILE_BYTES = 2 * _MEGABYTE
MAX_ENTRIES = 20_000


class Frozen(BaseModel):
    model_config = ConfigDict(frozen=True)


class ImportState(StrEnum):
    RUNNING = "running"
    DONE = "done"
    FAILED = "failed"


class ProblemReason(StrEnum):
    DAMAGED = "damaged"
    TOO_BIG = "too_big"
    CHANGED = "changed"
    DAY_HAS_PAGE = "day_has_page"


class Problem(Frozen):
    """A file that was not imported."""

    path: str
    reason: ProblemReason
    # The note of yours that was left as it is.
    note_id: UUID | None = None
    day: date | None = None


class ImportReport(Frozen):
    """The last import: how far it is, and then what came of it."""

    file_name: str
    cloud_allowed: bool
    state: ImportState
    # Markdown files in the zip, and how many have been read.
    total: int
    done: int = 0
    notes_added: int = 0
    journal_pages_added: int = 0
    already_here: int = 0
    not_imported: tuple[Problem, ...] = ()
    started_at: datetime


class FolderRefusedError(Exception):
    """Nothing was imported."""


class NotAZipError(FolderRefusedError):
    def __init__(self) -> None:
        super().__init__("This is not a zip file that can be read.")


class ZipTooLargeError(FolderRefusedError):
    def __init__(self) -> None:
        super().__init__(
            "A zip can be up to 500 MB, unpack to 2 GB and hold 20,000 files."
        )


class NoMarkdownError(FolderRefusedError):
    def __init__(self) -> None:
        super().__init__("There is no Markdown file in this zip.")


class ImportRunningError(FolderRefusedError):
    def __init__(self) -> None:
        super().__init__("An import is already running. Wait until it ends.")
