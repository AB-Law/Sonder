"""Reads a zipped folder. Nothing is unpacked onto the disk."""

import zlib
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path, PurePosixPath
from zipfile import BadZipFile, ZipFile, ZipInfo

from sonder.library.folder_import_schemas import (
    MAX_ENTRIES,
    MAX_FILE_BYTES,
    MAX_UNPACKED_BYTES,
    NoMarkdownError,
    NotAZipError,
    ProblemReason,
    ZipTooLargeError,
)
from sonder.library.schemas import MAX_IMAGE_BYTES
from sonder.library.zip_gate import GatedFile

_PICTURES = frozenset({".png", ".jpg", ".jpeg", ".gif", ".webp"})
# What the zip library raises for a file that is cut short, altered or encrypted.
_UNREADABLE = (BadZipFile, zlib.error, EOFError, NotImplementedError, RuntimeError)


@dataclass(frozen=True)
class MarkdownFile:
    path: str
    text: str
    sha256: str
    # The time of day the zip has for it, with no time zone.
    zipped_at: tuple[int, ...]


class UnreadableFileError(Exception):
    def __init__(self, reason: ProblemReason) -> None:
        super().__init__(reason)
        self.reason = reason


def markdown_entries(archive: ZipFile) -> list[ZipInfo]:
    """The Markdown files, each path once. Hidden files and folders are left."""
    entries = archive.infolist()
    if len(entries) > MAX_ENTRIES:
        raise ZipTooLargeError
    if sum(entry.file_size for entry in entries) > MAX_UNPACKED_BYTES:
        raise ZipTooLargeError
    found = {
        entry.filename: entry
        for entry in entries
        if not entry.is_dir() and _is_wanted(PurePosixPath(entry.filename))
    }
    return [found[name] for name in sorted(found)]


def _is_wanted(path: PurePosixPath) -> bool:
    hidden = any(part.startswith(".") or part == "__MACOSX" for part in path.parts)
    return path.suffix.lower() == ".md" and not hidden


def count_markdown(source: Path) -> int:
    """Checks the zip before it is accepted."""
    try:
        with GatedFile(source) as file, ZipFile(file) as archive:
            count = len(markdown_entries(archive))
    except (*_UNREADABLE, ValueError):
        raise NotAZipError from None
    if not count:
        raise NoMarkdownError
    return count


def file_entries(archive: ZipFile) -> dict[str, ZipInfo]:
    """Every file by its path, for links and pictures to be found in."""
    return {entry.filename: entry for entry in archive.infolist() if not entry.is_dir()}


def unpacked_bytes(source: Path) -> int:
    """What a checked zip's Markdown and pictures add up to."""
    with ZipFile(source) as archive:
        notes = sum(entry.file_size for entry in markdown_entries(archive))
        pictures = sum(
            entry.file_size
            for name, entry in file_entries(archive).items()
            if PurePosixPath(name).suffix.lower() in _PICTURES
        )
    return notes + pictures


def read_picture(archive: ZipFile, entry: ZipInfo) -> bytes:
    """A file that may be a picture. One too big comes back one byte over."""
    try:
        with archive.open(entry) as opened:
            return opened.read(MAX_IMAGE_BYTES + 1)
    except (*_UNREADABLE, ValueError, OSError):
        raise UnreadableFileError(ProblemReason.DAMAGED) from None


def read_file(archive: ZipFile, entry: ZipInfo) -> MarkdownFile:
    try:
        with archive.open(entry) as opened:
            # One byte more than is allowed, so a bigger file is refused unread.
            data = opened.read(MAX_FILE_BYTES + 1)
    except (*_UNREADABLE, ValueError, OSError):
        raise UnreadableFileError(ProblemReason.DAMAGED) from None
    if len(data) > MAX_FILE_BYTES:
        raise UnreadableFileError(ProblemReason.TOO_BIG)
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise UnreadableFileError(ProblemReason.DAMAGED) from None
    if "\x00" in text:
        raise UnreadableFileError(ProblemReason.DAMAGED)
    return MarkdownFile(entry.filename, text, sha256(data).hexdigest(), entry.date_time)
