"""The public side of the library module."""

from hashlib import sha256
from pathlib import Path
from uuid import UUID

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.library import repository
from sonder.library.export_schemas import FORMAT_VERSION, Export
from sonder.library.export_service import JSON_NAME, ExportFormat, Exports
from sonder.library.files import ImageFiles
from sonder.library.image_kinds import kind_of
from sonder.library.import_schemas import (
    DamagedExportError,
    Imported,
    ImportRefusedError,
    NotAnExportError,
    NotEmptyError,
    UnknownVersionError,
)
from sonder.library.import_service import Imports
from sonder.library.schemas import (
    MAX_IMAGE_BYTES,
    Image,
    ImageError,
    ImageIdReusedError,
    ImageKind,
    ImageNoteNotFoundError,
    ImageNotFoundError,
    ImageTooLargeError,
    NotAnImageError,
)
from sonder.library.tables import ImageRow
from sonder.notes.service import NoteReferences

__all__ = [
    "FORMAT_VERSION",
    "JSON_NAME",
    "MAX_IMAGE_BYTES",
    "DamagedExportError",
    "Export",
    "ExportFormat",
    "Exports",
    "Image",
    "ImageError",
    "ImageIdReusedError",
    "ImageKind",
    "ImageNotFoundError",
    "ImageNoteNotFoundError",
    "ImageTooLargeError",
    "Images",
    "ImportRefusedError",
    "Imported",
    "Imports",
    "NotAnExportError",
    "NotAnImageError",
    "NotEmptyError",
    "UnknownVersionError",
]


class Images:
    """Keeps and returns the images in the owner's own notes."""

    def __init__(self, database: Database, folder: Path) -> None:
        self._database = database
        self._files = ImageFiles(folder)
        self._notes = NoteReferences(database)

    async def add(
        self, owner: AccountId, note_id: UUID, image_id: UUID, data: bytes
    ) -> None:
        """Keep an image for a note. Sending the same one again changes nothing."""
        kind = kind_of(data)
        if not await self._notes.names(owner, [note_id]):
            raise ImageNoteNotFoundError(note_id)
        sent = ImageRow(
            id=image_id,
            owner_id=owner,
            note_id=note_id,
            content_type=kind,
            sha256=sha256(data).hexdigest(),
        )
        # The row is kept only if the file was written.
        async with self._database.transaction() as session:
            await repository.add_if_new(session, sent)
            stored = await repository.by_id(session, owner, image_id)
            # Not there means another account has the ID.
            if stored is None or _differs(stored, sent):
                raise ImageIdReusedError(image_id)
            await self._files.write(owner, image_id, data)

    async def read(self, owner: AccountId, image_id: UUID) -> Image:
        async with self._database.transaction() as session:
            row = await repository.by_id(session, owner, image_id)
        data = await self._files.read(owner, image_id) if row else None
        if row is None or data is None:
            raise ImageNotFoundError(image_id)
        return Image(kind=ImageKind(row.content_type), data=data)


def _differs(stored: ImageRow, sent: ImageRow) -> bool:
    return (stored.note_id, stored.sha256) != (sent.note_id, sent.sha256)
