"""Reads the text of a PDF with pypdf. Nothing in the file is run."""

import re
from dataclasses import dataclass
from io import BytesIO

from pypdf import PdfReader

from sonder.library.pdf_schemas import (
    MAX_PDF_CHARACTERS,
    MAX_PDF_PAGES,
    DamagedPdfError,
    LockedPdfError,
    NotAPdfError,
    PdfRefusedError,
    PdfTooLargeError,
    ScannedPdfError,
)

# Characters the database cannot keep.
_UNSTORABLE = re.compile("[\x00\ud800-\udfff]")
_BLANK_LINES = re.compile(r"\n\s*\n")
# A PDF may have a little before this mark.
_MARK = b"%PDF-"
_MARK_WITHIN = 1024


@dataclass(frozen=True)
class PdfText:
    # The paragraphs, in reading order.
    blocks: tuple[str, ...]
    pages: int
    pages_with_text: int


def read_pdf(data: bytes) -> PdfText:
    """Raises PdfRefusedError. Slow for a large file, so run it in a thread."""
    if _MARK not in data[:_MARK_WITHIN]:
        raise NotAPdfError
    try:
        return _read(data)
    except PdfRefusedError:
        raise
    # A damaged file makes pypdf raise almost any kind of error.
    except Exception:
        raise DamagedPdfError from None


def _read(data: bytes) -> PdfText:
    reader = PdfReader(BytesIO(data))
    # Many PDFs are locked only against changes, and open with no password.
    if reader.is_encrypted and not reader.decrypt(""):
        raise LockedPdfError
    if len(reader.pages) > MAX_PDF_PAGES:
        raise PdfTooLargeError
    blocks: list[str] = []
    with_text = size = 0
    for page in reader.pages:
        found = _blocks(page.extract_text())
        size += sum(map(len, found))
        if size > MAX_PDF_CHARACTERS:
            raise PdfTooLargeError
        with_text += bool(found)
        blocks.extend(found)
    if not blocks:
        raise ScannedPdfError
    return PdfText(tuple(blocks), len(reader.pages), with_text)


def _blocks(page: str) -> list[str]:
    clean = _UNSTORABLE.sub("", page.replace("\r\n", "\n").replace("\r", "\n"))
    blocks = (
        "\n".join(line.strip() for line in block.split("\n")).strip()
        for block in _BLANK_LINES.split(clean)
    )
    return [block for block in blocks if block]
