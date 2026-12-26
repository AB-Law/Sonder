from uuid import uuid4

import pytest

from sonder.notes.paragraphs import paragraphs_in
from sonder.notes.schemas import Content, InvalidContentError


def test_finds_nested_paragraphs_in_reading_order() -> None:
    heading, item = uuid4(), uuid4()
    document: Content = {
        "type": "doc",
        "content": [
            {
                "type": "heading",
                "attrs": {"id": str(heading), "level": 1},
                "content": [{"type": "text", "text": "Title"}],
            },
            {
                "type": "bulletList",
                "content": [
                    {
                        "type": "listItem",
                        "content": [
                            {
                                "type": "paragraph",
                                "attrs": {"id": str(item)},
                                "content": [
                                    {"type": "text", "text": "one"},
                                    {"type": "hardBreak"},
                                    {"type": "text", "text": "two"},
                                ],
                            }
                        ],
                    }
                ],
            },
        ],
    }

    found = paragraphs_in(document)

    assert [(p.id, p.text) for p in found] == [(heading, "Title"), (item, "one\ntwo")]


@pytest.mark.parametrize(
    "content",
    [
        {"content": []},
        {"type": "doc", "content": [{"type": "paragraph"}]},
        {"type": "doc", "content": [{"type": "paragraph", "attrs": {"id": "1"}}]},
        {
            "type": "doc",
            "content": [{"type": "paragraph", "attrs": {"id": str(uuid4())}}] * 2,
        },
    ],
    ids=["not a document", "no ID", "ID that is not a UUID", "same ID twice"],
)
def test_refuses_a_document_without_distinct_paragraph_ids(content: Content) -> None:
    with pytest.raises(InvalidContentError):
        paragraphs_in(content)
