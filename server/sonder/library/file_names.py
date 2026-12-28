"""Makes file names from note names that work on Windows, Mac and Linux."""

import re
import unicodedata

# Most systems allow 255 bytes. Hindi and Tamil letters take three each.
_MOST_BYTES = 120
_FORBIDDEN = re.compile(r'[<>:"/\\|?*\x00-\x1f\x7f]+')
_RESERVED = re.compile(r"^(con|prn|aux|nul|com\d|lpt\d)(\.|$)", re.IGNORECASE)


def file_name(name: str) -> str:
    """Without an ending. "Untitled" if nothing usable is left."""
    cleaned = _FORBIDDEN.sub(" ", unicodedata.normalize("NFC", name))
    cleaned = " ".join(cleaned.split())
    cut = cleaned.encode()[:_MOST_BYTES].decode(errors="ignore").strip(" .")
    if not cut:
        return "Untitled"
    return f"_{cut}" if _RESERVED.match(cut) else cut


class Names:
    """Gives each file its own path, also where capitals do not count."""

    def __init__(self) -> None:
        self._taken: set[str] = set()

    def path(self, folder: str, name: str) -> str:
        base = f"{folder}/{file_name(name)}"
        found, number = f"{base}.md", 1
        while found.casefold() in self._taken:
            number += 1
            found = f"{base} {number}.md"
        self._taken.add(found.casefold())
        return found
