"""Finds what an address written in one file of a zip leads to.

Addresses are read from the file's folder, or else from the top of the zip.
Nothing outside the zip is ever read or fetched.
"""

import posixpath
import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from urllib.parse import unquote
from uuid import UUID, uuid5
from zipfile import ZipFile, ZipInfo

from sonder.library.folder_import_schemas import MissingKind
from sonder.library.folder_zip import UnreadableFileError, read_picture
from sonder.library.image_kinds import kind_of
from sonder.library.markdown_words import NoteTarget
from sonder.library.schemas import ImageError, ImageKind

# `https:`, `mailto:` and the like: an address that is not a file of the zip.
_SCHEME = re.compile(r"[a-z][a-z0-9+.-]*:", re.IGNORECASE)


@dataclass(frozen=True)
class Contents:
    """The zip of one run, and the notes its Markdown files become."""

    archive: ZipFile
    # Every file, by its path.
    entries: Mapping[str, ZipInfo]
    run_id: UUID
    targets: Mapping[str, NoteTarget] = field(default_factory=dict[str, NoteTarget])


@dataclass(frozen=True)
class Picture:
    image_id: UUID
    kind: ImageKind
    entry: ZipInfo


class References:
    """The lookups for one file. It remembers what was found and what was not."""

    def __init__(self, contents: Contents, path: str) -> None:
        self._contents = contents
        self._folder = posixpath.dirname(path)
        self.pictures: dict[UUID, Picture] = {}
        # Each address that led nowhere, as written, and why.
        self.missing: dict[str, MissingKind] = {}

    def note(self, address: str) -> NoteTarget | None:
        written = _file_part(address)
        if written is None or not written.lower().endswith(".md"):
            return None
        for found in self._paths(written):
            target = self._contents.targets.get(found)
            if target is not None:
                return target
        there = any(found in self._contents.entries for found in self._paths(written))
        self.missing[written] = (
            MissingKind.LINK_NOT_IMPORTED if there else MissingKind.LINK
        )
        return None

    def picture(self, address: str) -> str | None:
        """`address` comes already unquoted."""
        if not address or _SCHEME.match(address):
            return None
        entry = next(
            (
                self._contents.entries[found]
                for found in self._paths(address)
                if found in self._contents.entries
            ),
            None,
        )
        if entry is None:
            self.missing[address] = MissingKind.PICTURE
            return None
        try:
            kind = kind_of(read_picture(self._contents.archive, entry))
        except (ImageError, UnreadableFileError):
            self.missing[address] = MissingKind.PICTURE_UNUSABLE
            return None
        # One image for a file of the zip, however many notes show it.
        image_id = uuid5(self._contents.run_id, entry.filename)
        self.pictures[image_id] = Picture(image_id, kind, entry)
        return str(image_id)

    def _paths(self, written: str) -> tuple[str, ...]:
        """Where in the zip this could be. A path that leaves the zip is nowhere."""
        beside = posixpath.join(self._folder, written)
        from_top = written.lstrip("/")
        tried = (from_top,) if written.startswith("/") else (beside, from_top)
        return tuple(posixpath.normpath(path) for path in tried)


def _file_part(address: str) -> str | None:
    """The path of a link to a file, without the place within it."""
    if _SCHEME.match(address):
        return None
    return unquote(address.split("#", maxsplit=1)[0]) or None
