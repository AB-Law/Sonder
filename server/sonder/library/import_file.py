"""Reads an export's zip file. It is never unpacked onto the disk."""

import zlib
from collections.abc import Generator
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
from typing import Literal
from zipfile import BadZipFile, ZipFile

from pydantic import BaseModel, ValidationError

from sonder.library.export_schemas import (
    FORMAT_VERSION,
    ArchivedFile,
    ArchivedImage,
    Export,
)
from sonder.library.export_service import JSON_NAME
from sonder.library.image_kinds import kind_of
from sonder.library.import_schemas import (
    DamagedExportError,
    NotAnExportError,
    UnknownVersionError,
)
from sonder.library.pdf_schemas import MAX_PDF_BYTES
from sonder.library.schemas import MAX_IMAGE_BYTES, ImageError

# What the zip library raises for a file that is cut short, altered or encrypted.
_UNREADABLE = (BadZipFile, zlib.error, EOFError, NotImplementedError, RuntimeError)


class _Header(BaseModel):
    """Read first, so that a newer format is named as such."""

    format: Literal["sonder-export"]
    format_version: int


@contextmanager
def opened(source: Path) -> Generator[ZipFile]:
    """Raises OSError if the file itself cannot be read."""
    try:
        with ZipFile(source) as archive:
            yield archive
    except _UNREADABLE:
        raise DamagedExportError from None


def read_export(archive: ZipFile) -> Export:
    try:
        text = archive.read(JSON_NAME)
        header = _Header.model_validate_json(text)
    except (KeyError, ValidationError):
        raise NotAnExportError from None
    if header.format_version != FORMAT_VERSION:
        raise UnknownVersionError
    try:
        return Export.model_validate_json(text)
    except ValidationError:
        raise DamagedExportError from None


def read_image(archive: ZipFile, image: ArchivedImage, name: str) -> bytes:
    """The picture, only if it is exactly the one that was exported."""
    try:
        with archive.open(name) as entry:
            # One byte more than is kept, so a bigger file is refused unread.
            data = entry.read(MAX_IMAGE_BYTES + 1)
        kind = kind_of(data)
    except (KeyError, ImageError):
        raise DamagedExportError from None
    if kind != image.content_type or sha256(data).hexdigest() != image.sha256:
        raise DamagedExportError
    return data


def read_attached(archive: ZipFile, kept: ArchivedFile, name: str) -> bytes:
    """The file, only if it is exactly the one that was exported."""
    try:
        with archive.open(name) as entry:
            data = entry.read(MAX_PDF_BYTES + 1)
    except KeyError:
        raise DamagedExportError from None
    if len(data) > MAX_PDF_BYTES or sha256(data).hexdigest() != kept.sha256:
        raise DamagedExportError
    return data
