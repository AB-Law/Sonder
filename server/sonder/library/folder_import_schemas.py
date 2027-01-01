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


class MissingKind(StrEnum):
    # A link to a file that is not in the zip, or that did not come in.
    LINK = "link"
    LINK_NOT_IMPORTED = "link_not_imported"
    PICTURE = "picture"
    PICTURE_UNUSABLE = "picture_unusable"
    FIELD = "field"


class Missing(Frozen):
    """Something a file has that its note does not."""

    path: str
    note_id: UUID
    kind: MissingKind
    # The address as written, or the field's name.
    what: str
    # Read when the report is asked for, so it is never stored here.
    name: str = ""


# The report lists this many. `missing_total` counts them all.
MAX_MISSING_LISTED = 200


class PdfAdded(Frozen):
    """The note an imported PDF became, or the one it became before."""

    note_id: UUID
    file_id: UUID
    pages: int
    pages_with_text: int
    # Read when the report is asked for, so it is never stored here.
    name: str = ""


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
    missing: tuple[Missing, ...] = ()
    missing_total: int = 0
    # Set when the last import was a PDF.
    pdf: PdfAdded | None = None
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
