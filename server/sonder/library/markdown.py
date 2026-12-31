"""Turns an editor document into Markdown. No database and no files.

Anything it does not know is passed through to the words inside, so that an
export never drops text.
"""

import re
from collections.abc import Callable, Mapping
from itertools import groupby

from pydantic import BaseModel, JsonValue

from sonder.library.markdown_links import link

# Where an image is, from the Markdown file. None if the export does not have it.
ImageLink = Callable[[str], str | None]


class Mark(BaseModel):
    type: str
    attrs: dict[str, JsonValue] | None = None


class Node(BaseModel):
    type: str
    attrs: dict[str, JsonValue] | None = None
    text: str = ""
    marks: list[Mark] = []
    content: list["Node"] = []

    def attr(self, name: str) -> JsonValue:
        return (self.attrs or {}).get(name)


# What goes before and after marked words. Font and size have no Markdown.
_WRAPS: Mapping[str, tuple[str, str]] = {
    "bold": ("**", "**"),
    "italic": ("*", "*"),
    "strike": ("~~", "~~"),
    "underline": ("<u>", "</u>"),
    "highlight": ("<mark>", "</mark>"),
}
_ORDER = tuple(_WRAPS)
_HEADINGS = range(1, 7)

# An `&` only counts where it would be read as a code, such as `&amp;`.
_SPECIAL = re.compile(r"[\\`*\[\]<>~]|&(?=#?\w+;)|(?<![^\W_])_|_(?![^\W_])")
# Markdown drops such signs from the end of a heading.
_CLOSING = re.compile(r"(^|\s)(#+)$")
# What would turn the start of a line into a heading, list, quote or rule.
_LINE_START = re.compile(r"^(\s*)(#{1,6}(?=\s|$)|[-+=|]|\d{1,9}(?=[.)](\s|$)))")


def escape(text: str) -> str:
    return _SPECIAL.sub(lambda found: "\\" + found.group(0), text)


def _escape_start(line: str) -> str:
    found = _LINE_START.match(line)
    if found is None:
        return line
    indent, mark = found.group(1), found.group(2)
    rest = line[found.end() :]
    # A number is kept, and the dot after it is escaped.
    if mark[0].isdigit():
        return f"{indent}{mark}\\{rest}"
    return f"{indent}\\{mark}{rest}"


def to_markdown(content: Mapping[str, JsonValue], image: ImageLink) -> str:
    return _blocks(Node.model_validate(content).content, image)


def _blocks(nodes: list[Node], image: ImageLink, between: str = "\n\n") -> str:
    written = (_block(node, image) for node in nodes)
    return between.join(part for part in written if part)


def _block(node: Node, image: ImageLink) -> str:
    writer = _BLOCK_WRITERS.get(node.type)
    if writer is not None:
        return writer(node, image)
    return _blocks(node.content, image)


def _paragraph(node: Node, _image: ImageLink) -> str:
    return "\n".join(_escape_start(line) for line in _inline(node).split("\n"))


def _heading(node: Node, _image: ImageLink) -> str:
    level = node.attr("level")
    marks = "#" * (level if isinstance(level, int) and level in _HEADINGS else 1)
    words = _CLOSING.sub(r"\1\\\2", _inline(node).replace("\\\n", " "))
    return f"{marks} {words}" if words else ""


def _quote(node: Node, image: ImageLink) -> str:
    inside = _blocks(node.content, image)
    return "\n".join(f"> {line}".rstrip() for line in inside.split("\n"))


def _code(node: Node, _image: ImageLink) -> str:
    words = "".join(child.text for child in node.content)
    fence = _fence(words, at_least=3)
    return f"{fence}\n{words}\n{fence}"


def _fence(words: str, at_least: int) -> str:
    """Backticks that are longer than any inside the words."""
    longest = max((len(run) for run in re.findall("`+", words)), default=0)
    return "`" * max(at_least, longest + 1)


def _rule(_node: Node, _image: ImageLink) -> str:
    return "---"


def _picture(node: Node, image: ImageLink) -> str:
    alt = escape(str(node.attr("alt") or "")).replace("\n", " ")
    link = image(str(node.attr("imageId")))
    return f"![{alt}]({link})" if link else f"*Missing picture: {alt}*"


def _item(marker: str, node: Node, image: ImageLink) -> str:
    first, *rest = _inside_item(node, image).split("\n")
    indent = " " * len(marker.split("[", maxsplit=1)[0])
    lines = [f"{marker}{first}".rstrip()]
    lines += [f"{indent}{line}" if line else "" for line in rest]
    return "\n".join(lines)


def _inside_item(item: Node, image: ImageLink) -> str:
    """A list goes on the next line. Anything else needs a blank line before it."""
    written = ""
    for child in item.content:
        part = _block(child, image)
        if part:
            gap = "\n" if _may_follow_at_once(child) else "\n\n"
            written += f"{gap}{part}" if written else part
    return written


def _may_follow_at_once(node: Node) -> bool:
    """Whether Markdown sees the list start without a blank line."""
    if node.type == "orderedList":
        return node.attr("start") in (None, 1)
    return node.type in ("bulletList", "taskList")


def _bullets(node: Node, image: ImageLink) -> str:
    return "\n".join(_item("- ", child, image) for child in node.content)


def _numbers(node: Node, image: ImageLink) -> str:
    start = node.attr("start")
    first = start if isinstance(start, int) else 1
    return "\n".join(
        _item(f"{number}. ", child, image)
        for number, child in enumerate(node.content, start=first)
    )


def _checks(node: Node, image: ImageLink) -> str:
    return "\n".join(
        _item("- [x] " if child.attr("checked") is True else "- [ ] ", child, image)
        for child in node.content
    )


def _table(node: Node, image: ImageLink) -> str:
    rows = [[_cell(cell, image) for cell in row.content] for row in node.content]
    if not rows:
        return ""
    width = max(len(row) for row in rows)
    lines = [f"| {' | '.join(row + [''] * (width - len(row)))} |" for row in rows]
    # Markdown needs a line under the first row, which it shows as the header.
    lines.insert(1, "|" + " --- |" * width)
    return "\n".join(lines)


def _cell(node: Node, image: ImageLink) -> str:
    inside = _blocks(node.content, image, between="\n")
    return inside.replace("\\\n", "\n").replace("|", "\\|").replace("\n", "<br>")


_BLOCK_WRITERS: Mapping[str, Callable[[Node, ImageLink], str]] = {
    "paragraph": _paragraph,
    "heading": _heading,
    "blockquote": _quote,
    "codeBlock": _code,
    "horizontalRule": _rule,
    "noteImage": _picture,
    "bulletList": _bullets,
    "orderedList": _numbers,
    "taskList": _checks,
    "table": _table,
}


def _inline(node: Node) -> str:
    """A link goes round the other marks, so that its words stay in one piece."""
    written = ""
    for address, group in groupby(node.content, key=_address):
        runs = list(group)
        words = _marked(runs, _ORDER)
        if address:
            words = link(words, address, "".join(run.text for run in runs))
            # "![" would be a picture.
            if written.endswith("!") and words.startswith("["):
                written = f"{written[:-1]}\\!"
        written += words
    return written


def _address(run: Node) -> str:
    found = (mark.attrs for mark in run.marks if mark.type == "link" and mark.attrs)
    return next((str(attrs.get("href") or "") for attrs in found), "")


def _marked(runs: list[Node], marks: tuple[str, ...]) -> str:
    """Wraps neighbours that share a mark once, so their signs do not collide."""
    if not marks:
        return "".join(_run(run) for run in runs)
    mark, rest = marks[0], marks[1:]
    parts: list[str] = []
    for has_it, group in groupby(runs, key=lambda run: _has(run, mark)):
        inside = _marked(list(group), rest)
        parts.append(_wrap(inside, *_WRAPS[mark]) if has_it else inside)
    return "".join(parts)


def _has(run: Node, mark: str) -> bool:
    return any(found.type == mark for found in run.marks)


def _wrap(words: str, before: str, after: str) -> str:
    """Spaces stay outside, where Markdown needs them."""
    inside = words.strip()
    if not inside:
        return words
    start = words[: len(words) - len(words.lstrip())]
    end = words[len(words.rstrip()) :]
    return f"{start}{before}{inside}{after}{end}"


def _run(run: Node) -> str:
    if run.type == "hardBreak":
        return "\\\n"
    if run.type == "noteLink":
        # The words stay. The file's list of links says where they lead.
        return escape(str(run.attr("name") or ""))
    if _has(run, "code"):
        fence = _fence(run.text, at_least=1)
        pad = " " if run.text.startswith("`") or run.text.endswith("`") else ""
        return f"{fence}{pad}{run.text}{pad}{fence}"
    return escape(run.text) + _marked(run.content, ())
