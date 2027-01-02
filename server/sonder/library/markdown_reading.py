"""Turns a Markdown file into an editor note. No database and no files.

See markdown_reading.md for what is kept and how.
"""

import re
from collections.abc import Sequence
from dataclasses import dataclass

from markdown_it import MarkdownIt
from markdown_it.token import Token
from markdown_it.tree import SyntaxTreeNode

from sonder.graph.service import LinkKind
from sonder.library.editor_nodes import EditorNode, lines, node, paragraph
from sonder.library.markdown_blocks import Blocks
from sonder.library.markdown_fields import Fields, split_fields
from sonder.library.markdown_folder import LINK_WORDS
from sonder.library.markdown_words import (
    Lookups,
    NoteLookup,
    Picture,
    Wiki,
    no_note,
    no_picture,
)
from sonder.library.obsidian_syntax import tags_in

# markdown-it drops what is nested deeper than this, so such a file is not parsed.
_DEEPEST = 60
_KINDS = {words: kind for kind, words in LINK_WORDS.items()}
_LINK_LINE = re.compile(
    rf"({'|'.join(_KINDS)}): "
    r"(?:\[(?:\\.|[^\\\]])*\]\(([^()\s]+\.md)\)|\*removed note\*)"
    r"( \(found by AI\))?"
)


@dataclass(frozen=True)
class FileLink:
    """A link to another file, from the list an export ends a file with."""

    kind: LinkKind
    target: str
    found_by_ai: bool


@dataclass(frozen=True)
class ReadNote:
    content: EditorNode
    fields: Fields
    links: tuple[FileLink, ...]
    # The `#tags` written among the words.
    tags: tuple[str, ...] = ()


def read_markdown(
    markdown: str,
    picture: Picture = no_picture,
    note: NoteLookup = no_note,
    wiki: Wiki | None = None,
) -> ReadNote:
    """`picture` gives the ID of the image kept for a path written in the file,
    `note` the note another file becomes, and `wiki` what a `[[name]]` leads to.
    """
    source = markdown.removeprefix("\ufeff").replace("\r\n", "\n")
    fields, unused, body = split_fields(source)
    tokens = _parser().parse(body)
    if any(token.level >= _DEEPEST - 1 for token in tokens):
        return ReadNote(_document([paragraph(lines(source.strip()))]), Fields(), ())
    tree = SyntaxTreeNode(tokens).children
    links: tuple[FileLink, ...] = ()
    # Only a file with an ID was written by an export, with its links at the end.
    if fields.id is not None:
        tree, links = _without_links(tree)
    # An export of Sonder's own has no such signs: what looks like one was typed.
    obsidian = fields.id is None
    lookups = Lookups(picture, note, wiki if obsidian else None)
    blocks = Blocks(lookups, _used_labels(tokens)).read(tree)
    if unused:
        blocks.append(paragraph(lines(unused)))
    tags = tags_in(tokens) if obsidian else ()
    return ReadNote(_document(blocks), fields, links, tags)


def _parser() -> MarkdownIt:
    options = {
        "html": True,
        "maxNesting": _DEEPEST,
        "inline_definitions": True,
        "store_labels": True,
    }
    parser = MarkdownIt("commonmark", options).enable(["table", "strikethrough"])
    # Addresses stay as written, not percent-encoded.
    parser.normalizeLink = lambda url: url
    parser.normalizeLinkText = lambda link: link
    return parser


def _document(blocks: Sequence[EditorNode]) -> EditorNode:
    return node("doc", blocks or [paragraph()])


def _used_labels(tokens: Sequence[Token]) -> frozenset[str]:
    return frozenset(
        str(child.meta["label"])
        for token in tokens
        for child in token.children or []
        if "label" in child.meta
    )


def _without_links(
    tree: list[SyntaxTreeNode],
) -> tuple[list[SyntaxTreeNode], tuple[FileLink, ...]]:
    """Takes off a last "Links" heading and list, if it is the export's own."""
    if len(tree) < 2:  # noqa: PLR2004 - a heading and a list
        return tree, ()
    title, listed = tree[-2], tree[-1]
    if (title.type, title.tag, listed.type) != ("heading", "h2", "bullet_list"):
        return tree, ()
    found = [_LINK_LINE.fullmatch(_source(item)) for item in listed.children]
    if _source(title) != "Links" or not all(found):
        return tree, ()
    links = tuple(
        FileLink(_KINDS[line[1]], line[2], line[3] is not None)
        for line in found
        if line is not None and line[2] is not None
    )
    return tree[:-2], links


def _source(block: SyntaxTreeNode) -> str:
    """The Markdown inside a heading or a one-paragraph list item."""
    while block.type != "inline" and len(block.children) == 1:
        block = block.children[0]
    return block.content if block.type == "inline" else ""
