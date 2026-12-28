"""The kinds of image the library keeps, and why it refuses one."""

from dataclasses import dataclass
from enum import StrEnum

MAX_IMAGE_BYTES = 10 * 1024 * 1024
# The job that removes the file of an image that was deleted.
IMAGE_REMOVED_JOB = "library.image_removed"


class ImageKind(StrEnum):
    """The value is the content type the image is sent back with."""

    PNG = "image/png"
    JPEG = "image/jpeg"
    GIF = "image/gif"
    WEBP = "image/webp"


@dataclass(frozen=True)
class Image:
    kind: ImageKind
    data: bytes


class ImageError(Exception):
    """A refused request. Nothing was changed."""


class ImageNoteNotFoundError(ImageError):
    """The owner has no note with this ID."""


class ImageNotFoundError(ImageError):
    """The owner has no image with this ID."""


class ImageIdReusedError(ImageError):
    """A different image already has this ID."""


class NotAnImageError(ImageError):
    """The file is not an image of a kind that is kept."""


class ImageTooLargeError(ImageError):
    """The file is bigger than MAX_IMAGE_BYTES."""
