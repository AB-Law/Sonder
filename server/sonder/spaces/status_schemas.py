"""Where a note stands in a space. It shows while the space has labels on."""

from enum import StrEnum


class NoteStatus(StrEnum):
    DRAFT = "draft"
    CANON = "canon"
    DISCARDED = "discarded"
