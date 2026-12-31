"""Reading Markdown into an editor note: IMP-1 and IMP-2."""

from datetime import UTC, datetime
from uuid import UUID

import pytest
from pydantic import JsonValue

from sonder.graph.archive_schemas import ArchivedLink, GraphArchive
from sonder.graph.service import LinkKind, Origin, ReviewState
from sonder.library.export_schemas import ArchivedImage, Export
from sonder.library.markdown import to_markdown
from sonder.library.markdown_folder import markdown_files
from sonder.library.markdown_reading import FileLink, read_markdown
from sonder.library.schemas import ImageKind
from sonder.notes.paragraphs import paragraphs_in
from sonder.notes.schemas import Content
from sonder.notes.service import (
    ArchivedGroup,
    ArchivedMember,
    ArchivedNote,
    ArchivedValue,
    ArchivedVersion,
    FieldDefinition,
    FieldKind,
    NotesArchive,
    NoteType,
)

Block = dict[str, JsonValue]

NOTE, OTHER, IMAGE = (UUID(int=number) for number in (1, 2, 3))
WHEN = datetime(2026, 3, 4, 5, 6, tzinfo=UTC)


def words(text: str, *marks: str) -> Block:
    made: Block = {"type": "text", "text": text}
    if marks:
        made["marks"] = [{"type": mark} for mark in marks]
    return made


def block(kind: str, *content: Block, **attrs: JsonValue) -> Block:
    made: Block = {"type": kind}
    if attrs:
        made["attrs"] = attrs
    if content:
        made["content"] = list(content)
    return made


def paragraph(*content: Block) -> Block:
    return block("paragraph", *content)


def item(*content: Block) -> Block:
    return block("listItem", *content)


def without_ids(value: JsonValue) -> JsonValue:
    """The document as written here: paragraph IDs are new on every read."""
    if isinstance(value, list):
        return [without_ids(part) for part in value]
    if not isinstance(value, dict):
        return value
    kept = {key: without_ids(part) for key, part in value.items() if key != "id"}
    if kept.get("attrs") == {}:
        del kept["attrs"]
    return kept


def body(markdown: str) -> JsonValue:
    content = read_markdown(markdown).content
    paragraphs_in(content)  # Every paragraph has its own ID.
    return without_ids(content["content"])


DOCUMENT = block(
    "doc",
    block("heading", words("Day one #"), level=1),
    paragraph(
        words("very ", "bold"),
        words("both", "bold", "italic"),
        block("hardBreak"),
        words("under", "underline"),
        words(" "),
        words("lit", "highlight"),
        words(" "),
        words("gone", "strike"),
    ),
    paragraph(words("# not a heading, *stars* &amp; <tags> file_name_ [x] | `")),
    block("blockquote", paragraph(words("said"))),
    paragraph(
        {
            **words("a site"),
            "marks": [{"type": "link", "attrs": {"href": "https://x.org/a_(b)"}}],
        }
    ),
    block(
        "bulletList",
        item(paragraph(words("parent")), paragraph(words("more"))),
        item(
            paragraph(words("other")),
            block("bulletList", item(paragraph(words("child")))),
        ),
    ),
    block("horizontalRule"),
    block("orderedList", item(paragraph(words("third"))), start=3),
    block(
        "taskList",
        block("taskItem", paragraph(words("done")), checked=True),
        block("taskItem", paragraph(), checked=False),
    ),
    block(
        "table",
        block(
            "tableRow",
            block("tableHeader", paragraph(words("a|b"))),
            block("tableHeader", paragraph()),
        ),
        block(
            "tableRow",
            block("tableCell", paragraph(words("1"), block("hardBreak"), words("2"))),
            block("tableCell", paragraph(words("3"))),
        ),
    ),
    block("noteImage", imageId=str(IMAGE), alt="A [cat]"),
)


def version(content: Content) -> ArchivedVersion:
    return ArchivedVersion(
        id=UUID(int=9), number=1, based_on_id=None, content=content, created_at=WHEN
    )


def archived(note_id: UUID, content: Content, **changes: object) -> ArchivedNote:
    note = ArchivedNote(
        id=note_id,
        world_id=UUID(int=8),
        type_id=None,
        created_at=WHEN,
        field_values=(),
        versions=(version(content),),
        passages=(),
    )
    return note.model_copy(update=changes)


def an_export() -> Export:
    """One typed, tagged note with a link and a picture, and the note it links to."""
    author = FieldDefinition(id=UUID(int=4), name="Author", kind=FieldKind.TEXT)
    note = archived(
        NOTE,
        DOCUMENT,
        type_id=UUID(int=5),
        field_values=(ArchivedValue(field_id=author.id, value="Ana: a writer"),),
    )
    link = ArchivedLink(
        id=UUID(int=6),
        from_note_id=NOTE,
        to_note_id=OTHER,
        kind=LinkKind.PART_OF,
        passage_id=None,
        origin=Origin.AI,
        review_state=ReviewState.ACCEPTED,
        created_at=WHEN,
    )
    tag = ArchivedGroup(
        id=UUID(int=7),
        name='sea "trips"',
        members=(ArchivedMember(note_id=NOTE, added_at=WHEN),),
    )
    return Export(
        exported_at=WHEN,
        worlds=(),
        notes=NotesArchive(
            types=(NoteType(id=UUID(int=5), name="Book", fields=(author,)),),
            notes=(note, archived(OTHER, block("doc", paragraph()))),
            tags=(tag,),
            collections=(),
            daily_pages=(),
            inbox=(),
        ),
        graph=GraphArchive(links=(link,), map_positions=()),
        images=(
            ArchivedImage(
                id=IMAGE,
                note_id=NOTE,
                content_type=ImageKind.PNG,
                sha256="",
                created_at=WHEN,
                file=f"images/{IMAGE}.png",
            ),
        ),
    )


def test_an_exported_note_is_read_back() -> None:
    """IMP-1."""
    export = an_export()
    written = markdown_files(export)["notes/Untitled.md"]

    read = read_markdown(
        written, lambda path: str(IMAGE) if path.endswith(f"{IMAGE}.png") else None
    )

    assert without_ids(read.content) == without_ids(DOCUMENT)
    assert (read.fields.id, read.fields.created, read.fields.edited) == (
        NOTE,
        WHEN,
        WHEN,
    )
    assert read.fields.type_name == "Book"
    assert read.fields.values == {"Author": "Ana: a writer"}
    assert read.fields.tags == ('sea "trips"',)
    assert read.links == (FileLink(LinkKind.PART_OF, "Untitled%202.md", True),)
    paragraphs_in(read.content)


def test_web_links_of_every_written_shape_stay_links() -> None:
    link: Block = {"type": "link", "attrs": {"href": "https://x.org/a_(b)"}}

    assert body("[see](<https://x.org/a_(b)>)") == [
        paragraph({**words("see"), "marks": [link]})
    ]
    assert body("<HTTP://x.org>") == [
        paragraph(
            {
                **words("HTTP://x.org"),
                "marks": [{"type": "link", "attrs": {"href": "HTTP://x.org"}}],
            }
        )
    ]


@pytest.mark.parametrize(
    ("markdown", "kept"),
    [
        ("[plan](other.md)", "plan (other.md)"),
        ("[run](javascript:alert(1))", "[run](javascript:alert(1))"),
        ("<a@b.org>", "a@b.org"),
        ("![map](pics/a%20b.png)", "map (pics/a%20b.png)"),
        ("a `x*y` b", "a x*y b"),
        ("<span>hi</span> <u>lone", "<span>hi</span> <u>lone"),
        ("<div>\nblock\n</div>", "<div>\nblock\n</div>"),
        ("```py\n  if x:\n\n```", "py\n  if x:"),
        ("    indented code", "indented code"),
        ("[todo]: later", "[todo]: later"),
        ("---\nfoo: [\n---", None),
    ],
)
def test_what_the_editor_cannot_show_is_kept_as_words(
    markdown: str, kept: str | None
) -> None:
    """IMP-2."""
    content = read_markdown(markdown).content
    found = "\n".join(part.text for part in paragraphs_in(content))

    assert found == kept if kept is not None else "foo: [" in found
    assert "'link'" not in str(content)


def test_deeply_nested_text_is_kept_as_plain_words() -> None:
    """IMP-2: the parser would otherwise drop it."""
    nested = "".join(f"{'  ' * depth}- level {depth}\n" for depth in range(80))

    content = read_markdown(nested).content

    assert "level 79" in paragraphs_in(content)[0].text


def test_your_own_fields_are_kept_as_words_at_the_end() -> None:
    read = read_markdown("---\ntags: [a]\nmood: good\ncreated: someday\n---\nHello\n")

    assert read.fields.tags == ("a",)
    assert [part.text for part in paragraphs_in(read.content)] == [
        "Hello",
        "mood: good\ncreated: someday",
    ]


@pytest.mark.parametrize(
    "top",
    [
        "a: &a [x, x]\nb: *a",
        "a: !!python/object/apply:os.system [ls]",
        "created: 2026-13-45",
        "[" * 5000,
    ],
)
def test_unsafe_or_broken_fields_are_not_loaded(top: str) -> None:
    read = read_markdown(f"---\n{top}\n---\nHello\n")

    assert read.fields.created is None
    assert "Hello" in str(read.content)


def test_a_rule_at_the_top_is_not_taken_for_fields() -> None:
    assert body("---\n\nnote: this\n\n---") == [
        block("horizontalRule"),
        paragraph(words("note: this")),
        block("horizontalRule"),
    ]


def test_your_own_links_heading_stays_in_the_note() -> None:
    own = "## Links\n\n- Causes: [x](x.md)"

    assert read_markdown(own).links == ()
    assert "Links" in str(read_markdown(own).content)


def test_an_empty_file_is_one_empty_line() -> None:
    assert body("\ufeff\r\n") == [paragraph()]


def test_a_table_cell_reads_the_same_as_it_is_written() -> None:
    markdown = "| a<br>b |\n| --- |"
    content = read_markdown(markdown).content

    assert to_markdown(content, lambda _: None) == markdown
