"""What Obsidian writes on top of Markdown: `[[wiki links]]` and `#tags`.

Text in, pieces out. No database and no files.
"""

import re
from collections.abc import Iterator, Sequence
from dataclasses import dataclass

from markdown_it.token import Token

# `[[Note]]`, `[[Note|words]]` and, with `!` before it, an embedded file or note.
_WIKI = re.compile(r"(!?)\[\[([^\[\]|\n]+)(?:\|([^\[\]\n]*))?\]\]")
# A tag starts a line or follows a space, as in Obsidian. A heading's `# ` has a
# space after the sign, so it is not one.
_TAG = re.compile(r"(?<!\S)#([\w/-]+)")


@dataclass(frozen=True)
class WikiLink:
    written: str
    # The file it names, with any `#heading` inside that file.
    target: str
    # The words shown in its place, if the writer gave some.
    alias: str
    embedded: bool


def pieces(words: str) -> Iterator[str | WikiLink]:
    """The words in order, with each wiki link apart."""
    done = 0
    for found in _WIKI.finditer(words):
        if found.start() > done:
            yield words[done : found.start()]
        yield WikiLink(
            written=found[0],
            target=found[2].strip(),
            alias=(found[3] or "").strip(),
            embedded=found[1] == "!",
        )
        done = found.end()
    if done < len(words):
        yield words[done:]


def tags_in(tokens: Sequence[Token]) -> tuple[str, ...]:
    """The `#tags` in the words. Code, addresses and links hold none."""
    found: list[str] = []
    for token in tokens:
        linked = 0
        for child in token.children or []:
            linked += {"link_open": 1, "link_close": -1}.get(child.type, 0)
            if child.type == "text" and not linked:
                found += _tags(_WIKI.sub(" ", child.content))
    return tuple(dict.fromkeys(found))


def _tags(words: str) -> list[str]:
    # A number alone, such as `#12`, is not a tag.
    return [name for name in _TAG.findall(words) if not name.isdigit()]
