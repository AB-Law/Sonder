"""Which files are kept."""

import pytest

from sonder.library.image_kinds import kind_of
from sonder.library.service import (
    MAX_IMAGE_BYTES,
    ImageKind,
    ImageTooLargeError,
    NotAnImageError,
)

PNG = b"\x89PNG\r\n\x1a\n"


@pytest.mark.parametrize(
    ("data", "kind"),
    [
        (PNG, ImageKind.PNG),
        (b"\xff\xd8\xff\xe0", ImageKind.JPEG),
        (b"GIF89a", ImageKind.GIF),
        (b"RIFF\x00\x00\x00\x00WEBPVP8 ", ImageKind.WEBP),
    ],
)
def test_an_image_is_known_by_its_first_bytes(data: bytes, kind: ImageKind) -> None:
    assert kind_of(data) is kind


@pytest.mark.parametrize(
    "data", [b"", b"plain words", b"<svg></svg>", b"RIFF\x00\x00\x00\x00WAVE"]
)
def test_another_file_is_refused(data: bytes) -> None:
    with pytest.raises(NotAnImageError):
        kind_of(data)


def test_a_file_over_the_limit_is_refused() -> None:
    with pytest.raises(ImageTooLargeError):
        kind_of(PNG + bytes(MAX_IMAGE_BYTES))
