"""Decides what a file is from its first bytes, never from its name or label.

SVG is not kept: it can carry scripts.
"""

from sonder.library.schemas import (
    MAX_IMAGE_BYTES,
    ImageKind,
    ImageTooLargeError,
    NotAnImageError,
)

_STARTS = (
    (b"\x89PNG\r\n\x1a\n", ImageKind.PNG),
    (b"\xff\xd8\xff", ImageKind.JPEG),
    (b"GIF87a", ImageKind.GIF),
    (b"GIF89a", ImageKind.GIF),
)


def kind_of(data: bytes) -> ImageKind:
    """The kind of a file that may be kept."""
    if len(data) > MAX_IMAGE_BYTES:
        raise ImageTooLargeError
    for start, kind in _STARTS:
        if data.startswith(start):
            return kind
    # A WebP file is a RIFF file with its length between the two names.
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ImageKind.WEBP
    raise NotAnImageError
