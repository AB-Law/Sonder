"""URL-3: the Markdown export keeps a web link."""

import pytest
from pydantic import JsonValue

from sonder.library.markdown import to_markdown


def linked(text: str, address: str, *marks: str) -> dict[str, JsonValue]:
    link: JsonValue = {"type": "link", "attrs": {"href": address}}
    return {
        "type": "text",
        "text": text,
        "marks": [link, *({"type": m} for m in marks)],
    }


def written(*runs: dict[str, JsonValue]) -> str:
    paragraph: JsonValue = {"type": "paragraph", "content": list(runs)}
    return to_markdown({"type": "doc", "content": [paragraph]}, lambda _image: None)


@pytest.mark.parametrize(
    ("words", "address", "markdown"),
    [
        ("the map", "https://example.com/a", "[the map](https://example.com/a)"),
        (
            "https://example.com/a_b",
            "https://example.com/a_b",
            "<https://example.com/a_b>",
        ),
        ("a", "http://example.com/x_(y)", "[a](<http://example.com/x_(y)>)"),
        ("a|b", "https://example.com/a|<b>", "[a|b](https://example.com/a%7C%3Cb%3E)"),
    ],
)
def test_a_link_keeps_its_words_and_address(
    words: str, address: str, markdown: str
) -> None:
    assert written(linked(words, address)) == markdown


def test_one_link_goes_round_words_marked_in_different_ways() -> None:
    address = "https://example.com"

    markdown = written(linked("old ", address), linked("map", address, "bold"))

    assert markdown == f"[old **map**]({address})"


def test_a_link_after_an_exclamation_mark_is_not_a_picture() -> None:
    bang: dict[str, JsonValue] = {"type": "text", "text": "Look!"}

    assert written(bang, linked("here", "https://example.com")) == (
        "Look\\![here](https://example.com)"
    )


def test_another_kind_of_address_is_left_as_words() -> None:
    assert written(linked("click", "javascript:alert(1)")) == "click"
