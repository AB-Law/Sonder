"""Writes a web link in Markdown, around words that are already written."""

import re

_WEB_ADDRESS = re.compile(r"https?://[^\s]+", re.IGNORECASE)
# What would end the address early. A bar would split a table's cell.
_UNSAFE = re.compile(r"[\s<>\\|]")


def link(words: str, address: str, plain: str) -> str:
    """`plain` is the words without their marks and escapes."""
    if not _WEB_ADDRESS.fullmatch(address):
        return words
    target = _UNSAFE.sub(lambda found: f"%{ord(found.group(0)):02X}", address)
    if plain == address == target and words == plain:
        return f"<{target}>"
    if "(" in target or ")" in target:
        target = f"<{target}>"
    return f"[{words}]({target})"
