"""What an import reports, and why it refuses a file.

The messages are for the person. None of them repeats anything from the file,
which holds their writing.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Imported:
    """How much was brought in."""

    notes: int
    images: int
    # Pictures that were already missing when the export was made.
    missing_images: int


class ImportRefusedError(Exception):
    """Nothing was imported."""


class NotAnExportError(ImportRefusedError):
    def __init__(self) -> None:
        super().__init__("This is not a JSON export from Sonder.")


class UnknownVersionError(ImportRefusedError):
    def __init__(self) -> None:
        super().__init__(
            "This export is in a format this Sonder cannot read. "
            "Update Sonder and try again."
        )


class DamagedExportError(ImportRefusedError):
    def __init__(self) -> None:
        super().__init__("This export is damaged or was changed by hand.")


class NotEmptyError(ImportRefusedError):
    def __init__(self) -> None:
        super().__init__(
            "This Sonder already has writing in it. "
            "An export can only be loaded into an empty one."
        )
