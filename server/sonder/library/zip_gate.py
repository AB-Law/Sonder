"""Opens a zip that was just uploaded, without letting its list fill the memory.

The zip library reads the whole list of files at once, before their number can
be counted, so a list of millions would stop the server.
"""

import io

from sonder.library.folder_import_schemas import ZipTooLargeError

# Room for every file a zip may have, each with a long path. More than the
# biggest single piece read from a zip that passes.
MAX_READ_BYTES = 16 * 1024 * 1024


class GatedFile(io.FileIO):
    """A file that refuses to hand over too much in one go."""

    def read(self, size: int | None = -1, /) -> bytes:
        if size is not None and size > MAX_READ_BYTES:
            raise ZipTooLargeError
        return super().read(size)
