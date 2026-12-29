"""Remakes this folder's notes from a copy of LitBank. See the README.

uv run python -m evals.litbank.build <path to a LitBank checkout>
"""

import re
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

HERE = Path(__file__).resolve().parent
MOST_WORDS = 400
TYPES = {"PER": "person", "FAC": "place", "GPE": "place", "LOC": "place"}
BOOKS = (
    "1342_pride_and_prejudice",
    "11_alices_adventures_in_wonderland",
    "120_treasure_island",
    "1400_great_expectations",
    "158_emma",
    "1260_jane_eyre_an_autobiography",
    "113_the_secret_garden",
    "155_the_moonstone",
    "145_middlemarch",
    "105_persuasion",
)
# LitBank splits punctuation from words, so it is put back.
CLOSING = frozenset(
    {",", ".", ";", ":", "!", "?", ")", "]", "'s", "n't", "'ll", "'re"}
    | {
        "'ve",
        "'d",
        "'m",
        "\u2019s",
        "n\u2019t",
        "\u2019ll",
        "\u2019re",
        "\u2019ve",
        "\u2019d",
        "\u2019m",
        "\u201d",
        "\u2019",
    }
)
OPENING = frozenset({"(", "[", "\u201c", "\u2018"})


@dataclass(frozen=True)
class Mention:
    cluster: str
    sentence: int
    first: int
    last: int
    words: str
    type: str
    proper: bool


def mentions(tsv: str) -> list[Mention]:
    rows = [line.split("\t") for line in tsv.splitlines()]
    clusters = {row[1]: row[2] for row in rows if row[0] == "COREF"}
    return [
        Mention(
            cluster=clusters.get(row[1], row[1]),
            sentence=int(row[2]),
            first=int(row[3]),
            last=int(row[5]),
            words=row[6],
            type=TYPES[row[7]],
            proper=row[8] == "PROP",
        )
        for row in rows
        if row[0] == "MENTION" and row[7] in TYPES and row[8] != "PRON"
    ]


def passage(sentences: Sequence[str]) -> list[list[str]]:
    taken: list[list[str]] = []
    words = 0
    for sentence in sentences:
        tokens = sentence.split()
        words += len(tokens)
        if words > MOST_WORDS:
            break
        taken.append(tokens)
    return taken


def slug(book: str, cluster: str) -> str:
    plain = re.sub(r"[^a-z0-9]+", "-", cluster.lower()).strip("-")
    return f"b{book.split('_', maxsplit=1)[0]}-{plain}"


def chosen(found: Sequence[Mention]) -> list[Mention]:
    """Names first, then other words for people and places; none may overlap."""
    taken: list[Mention] = []
    for mention in sorted(found, key=lambda m: (not m.proper, m.first - m.last)):
        if all(
            mention.sentence != other.sentence
            or mention.last < other.first
            or mention.first > other.last
            for other in taken
        ):
            taken.append(mention)
    return taken


def marked(sentences: Sequence[list[str]], found: Sequence[Mention], book: str) -> str:
    named = {m.cluster for m in found if m.proper}
    starts: dict[tuple[int, int], str] = {}
    ends: dict[tuple[int, int], str] = {}
    for mention in found:
        # Someone never named in the passage is fine to suggest, not required.
        # A named one's other words ("his wife") are left unmarked.
        if mention.cluster in named and not mention.proper:
            continue
        tilde = "" if mention.proper else "~"
        starts[mention.sentence, mention.first] = "{" + tilde
        ends[mention.sentence, mention.last] = f"|{slug(book, mention.cluster)}}}"
    text = ""
    glue = True
    for number, tokens in enumerate(sentences):
        for place, token in enumerate(tokens):
            gap = "" if glue or token in CLOSING else " "
            text += f"{gap}{starts.get((number, place), '')}{token}"
            text += ends.get((number, place), "")
            glue = token in OPENING
    return text


def build(litbank: Path) -> tuple[str, str]:
    world: list[str] = []
    blocks: list[str] = []
    for number, book in enumerate(BOOKS, start=1):
        brat = litbank / "coref" / "tsv" / f"{book}_brat.txt"
        sentences = passage(brat.read_text(encoding="utf-8").splitlines())
        tsv = litbank / "coref" / "tsv" / f"{book}_brat.ann"
        found = chosen(
            [
                m
                for m in mentions(tsv.read_text(encoding="utf-8"))
                if m.sentence < len(sentences)
            ]
        )
        blocks.append(f"## lb{number:02} story\n{marked(sentences, found, book)}\n")
        for cluster in sorted({m.cluster for m in found}):
            own = [m for m in found if m.cluster == cluster]
            world.append(f"{slug(book, cluster)} | {own[0].type} | {own[0].words} |")
    header = "# Made by build.py from LitBank (CC BY 4.0). Do not edit by hand.\n"
    return header + "\n".join(world) + "\n", "\n".join(blocks)


if __name__ == "__main__":
    world, notes = build(Path(sys.argv[1]))
    (HERE / "world.txt").write_text(world, encoding="utf-8")
    (HERE / "notes" / "litbank.md").write_text(notes, encoding="utf-8")
