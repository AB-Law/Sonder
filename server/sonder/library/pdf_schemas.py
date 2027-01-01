"""What is kept of an imported PDF, and why one is refused.

No message repeats anything from the file, which holds the person's writing.
"""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

MAX_PDF_BYTES = 25 * 1024 * 1024
# A file that is small on disk can still unpack to far more than is writing.
MAX_PDF_PAGES = 2000
MAX_PDF_CHARACTERS = 2 * 1024 * 1024


class AttachedFile(BaseModel):
    """A file kept with a note."""

    model_config = ConfigDict(frozen=True)

    id: UUID
    note_id: UUID
    name: str
    sha256: str
    created_at: datetime


class PdfRefusedError(Exception):
    """Nothing was imported."""


class NotAPdfError(PdfRefusedError):
    def __init__(self) -> None:
        super().__init__("This is not a PDF file.")


class DamagedPdfError(PdfRefusedError):
    def __init__(self) -> None:
        super().__init__("This PDF is damaged and could not be read.")


class LockedPdfError(PdfRefusedError):
    def __init__(self) -> None:
        super().__init__("This PDF needs a password. Save a copy without one.")


class ScannedPdfError(PdfRefusedError):
    def __init__(self) -> None:
        super().__init__(
            "This PDF has no text in it. It is probably a scanned picture, and "
            "Sonder cannot read text from pictures yet."
        )


class PdfTooLargeError(PdfRefusedError):
    def __init__(self) -> None:
        super().__init__("A PDF can be up to 25 MB and 2,000 pages.")
