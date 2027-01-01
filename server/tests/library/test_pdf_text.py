"""Reading the text of a PDF, and what is refused."""

import pytest

from sonder.library import pdf_text
from sonder.library.pdf_schemas import (
    DamagedPdfError,
    LockedPdfError,
    NotAPdfError,
    PdfRefusedError,
    PdfTooLargeError,
    ScannedPdfError,
)
from sonder.library.pdf_text import read_pdf
from tests.library.pdfs import locked, pdf


def test_the_text_of_each_page_is_read_in_order() -> None:
    read = read_pdf(pdf("The river rose.\nThe mill stopped.", "Priya left."))

    assert read.blocks == ("The river rose.\nThe mill stopped.", "Priya left.")
    assert (read.pages, read.pages_with_text) == (2, 2)


def test_a_page_with_no_text_among_others_is_counted() -> None:
    read = read_pdf(pdf("Words.", ""))

    assert (read.pages, read.pages_with_text) == (2, 1)


def test_a_pdf_locked_only_against_changes_is_read() -> None:
    assert read_pdf(locked(pdf("Open to read."), "")).blocks == ("Open to read.",)


@pytest.mark.parametrize(
    ("data", "refusal"),
    [
        (b"PK\x03\x04 a zip", NotAPdfError),
        (b"%PDF-1.4\nnothing else", DamagedPdfError),
        (pdf("", ""), ScannedPdfError),
        (locked(pdf("Secret."), "open sesame"), LockedPdfError),
    ],
)
def test_what_cannot_be_read_is_refused(
    data: bytes, refusal: type[PdfRefusedError]
) -> None:
    with pytest.raises(refusal):
        read_pdf(data)


@pytest.mark.parametrize("limit", ["MAX_PDF_PAGES", "MAX_PDF_CHARACTERS"])
def test_too_many_pages_or_too_much_text_is_refused(
    limit: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(pdf_text, limit, 1)

    with pytest.raises(PdfTooLargeError):
        read_pdf(pdf("One page.", "Two pages."))
