"""What a note looks like as Markdown, and what its file is called."""

import pytest
from pydantic import JsonValue

from sonder.library.file_names import Names, file_name
from sonder.library.markdown import to_markdown

Block = dict[str, JsonValue]


def words(text: str, *marks: str) -> Block:
    return {"type": "text", "text": text, "marks": [{"type": m} for m in marks]}


def block(kind: str, *content: Block, **attrs: JsonValue) -> Block:
    return {"type": kind, "attrs": attrs, "content": list(content)}


def paragraph(*content: Block) -> Block:
    return block("paragraph", *content)


def written(*content: Block) -> str:
    return to_markdown(block("doc", *content), lambda image: f"images/{image}.png")


def test_headings_marks_and_line_breaks() -> None:
    title = block("heading", words("Day one"), level=1)
    text = paragraph(
        words("very ", "bold"),
        words("both", "bold", "italic"),
        {"type": "hardBreak"},
        words("a`b", "code"),
        words(" hi", "highlight"),
    )

    assert written(title, text) == (
        "# Day one\n\n**very *both***\\\n``a`b`` <mark>hi</mark>"
    )


@pytest.mark.parametrize(
    ("typed", "kept"),
    [
        ("# not a heading", "\\# not a heading"),
        ("- not a list", "\\- not a list"),
        ("2026. A year", "2026\\. A year"),
        ("*stars* [and] <tags>", "\\*stars\\* \\[and\\] \\<tags\\>"),
        ("file_name_here _no_", "file_name_here \\_no\\_"),
        ("#hashtag and 3.5", "#hashtag and 3.5"),
    ],
)
def test_typed_signs_stay_as_typed(typed: str, kept: str) -> None:
    assert written(paragraph(words(typed))) == kept


def test_lists_checks_and_quotes() -> None:
    inner = block("bulletList", block("listItem", paragraph(words("child"))))
    bullets = block("bulletList", block("listItem", paragraph(words("parent")), inner))
    numbers = block(
        "orderedList", block("listItem", paragraph(words("third"))), start=3
    )
    checks = block(
        "taskList",
        block("taskItem", paragraph(words("done")), checked=True),
        block("taskItem", paragraph(words("not yet")), checked=False),
    )
    quote = block("blockquote", paragraph(words("said")))

    assert written(bullets, numbers, checks, quote) == (
        "- parent\n  - child\n\n3. third\n\n- [x] done\n- [ ] not yet\n\n> said"
    )


def test_tables_pictures_and_dividers() -> None:
    cell = block("tableCell", paragraph(words("a|b")))
    table = block("table", block("tableRow", cell, cell))
    picture: Block = {"type": "noteImage", "attrs": {"imageId": "7", "alt": "A cat"}}

    assert written(table, {"type": "horizontalRule"}, picture) == (
        "| a\\|b | a\\|b |\n| --- | --- |\n\n---\n\n![A cat](images/7.png)"
    )


def test_a_link_to_a_note_keeps_its_name() -> None:
    link = block("noteLink", noteId="7", name="Old *map*")

    assert written(paragraph(words("See "), link)) == "See Old \\*map\\*"


def test_words_inside_an_unknown_block_are_not_dropped() -> None:
    assert written(block("callout", paragraph(words("kept")))) == "kept"


@pytest.mark.parametrize(
    ("name", "made"),
    [
        ('a/b: "c"?', "a b c"),
        ("..\\..", "Untitled"),
        ("CON", "_CON"),
        ("", "Untitled"),
        ("नमस्ते வணக்கம் 🌻", "नमस्ते வணக்கம் 🌻"),
    ],
)
def test_file_names_are_safe(name: str, made: str) -> None:
    assert file_name(name) == made


def test_a_long_name_is_cut_without_breaking_a_letter() -> None:
    assert file_name("த" * 100) == "த" * 40


def test_two_notes_of_one_name_get_two_files() -> None:
    names = Names()

    assert [names.path("notes", name) for name in ("Plan", "plan")] == [
        "notes/Plan.md",
        "notes/plan 2.md",
    ]
