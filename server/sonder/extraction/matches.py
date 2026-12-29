"""What matching a note's findings gives."""

from sonder.extraction.findings import Frozen
from sonder.graph.service import NoteFindings


class Matches(Frozen):
    """`found` is ready to store. Its suggestions join nothing until you approve."""

    found: NoteFindings
