"""A question over 5,000 made-up notes takes under a second, without the model."""

import json
import random
import time
from collections.abc import Callable
from uuid import UUID, uuid4

import httpx2
import pytest
from sqlalchemy import insert, text

from sonder.ai_gateway.service import EMBEDDING_MODEL, AccountModels
from sonder.search.embedding_tables import PassageEmbeddingRow
from sonder.search.question_service import MeaningState, Question, QuestionPassages
from tests.accounts_in_database import OWNER
from tests.extraction.builders import Setup
from tests.extraction.conftest import Work, run, two_accounts

pytestmark = [pytest.mark.integration, pytest.mark.speed]
__all__ = ["run", "two_accounts"]

NOTES = 5_000
PARAGRAPHS = 3
# As long as bge-m3's.
NUMBERS = 1024
WORDS = [f"word{n}" for n in range(500)]
Row = dict[str, object]


async def fill(setup: Setup) -> None:
    """Notes of three paragraphs, each with words and numbers, put straight in."""
    made = random.Random(1)  # noqa: S311 -- the same made-up notes each run
    # Every number positive, so all paragraphs are "close": the worst case.
    numbers = [tuple(made.random() for _ in range(NUMBERS)) for _ in range(50)]
    notes: list[Row] = []
    versions: list[Row] = []
    passages: list[Row] = []
    kept: list[Row] = []
    for _ in range(NOTES):
        note, version = uuid4(), uuid4()
        keys = [uuid4() for _ in range(PARAGRAPHS)]
        lines = [" ".join(made.choices(WORDS, k=60)) for _ in keys]
        notes.append({"id": note})
        versions.append({"id": version, "note": note, "content": _doc(keys, lines)})
        for place, (key, line) in enumerate(zip(keys, lines, strict=True)):
            passages.append(
                {"note": note, "id": key, "at": place, "text": line, "v": version}
            )
            kept.append(
                {
                    "note_id": note,
                    "passage_id": key,
                    "owner_id": OWNER,
                    "model": EMBEDDING_MODEL,
                    "embedding": made.choice(numbers),
                }
            )
    async with setup.database.transaction() as session:
        await session.execute(
            text("INSERT INTO object (id, owner_id) VALUES (:id, 1)"), notes
        )
        await session.execute(
            text(
                "INSERT INTO object_version (id, object_id, number, content) "
                "VALUES (:id, :note, 1, CAST(:content AS jsonb))"
            ),
            versions,
        )
        await session.execute(
            text(
                "INSERT INTO passage (object_id, id, position, text, changed_in_id) "
                "VALUES (:note, :id, :at, :text, :v)"
            ),
            passages,
        )
        await session.execute(insert(PassageEmbeddingRow), kept)
    async with setup.database.transaction() as session:
        await session.execute(text("ANALYZE"))


def _doc(keys: list[UUID], lines: list[str]) -> str:
    content = [
        {
            "type": "paragraph",
            "attrs": {"id": str(key)},
            "content": [{"type": "text", "text": line}],
        }
        for key, line in zip(keys, lines, strict=True)
    ]
    return json.dumps({"type": "doc", "content": content})


def test_a_question_over_5000_notes_is_quick(run: Callable[[Work], None]) -> None:
    async def work(setup: Setup) -> None:
        await fill(setup)

        def reply(request: httpx2.Request) -> httpx2.Response:
            vector = [1.0] * NUMBERS
            body = {} if request.url.path == "/api/show" else {"embeddings": [vector]}
            return httpx2.Response(200, json=body)

        transport = httpx2.MockTransport(reply)
        models = AccountModels(setup.database, setup.settings, transport)
        finder = QuestionPassages(setup.database, models)
        question = Question(words="Where did word1 meet word2 and word3?")

        started = time.perf_counter()
        found = await finder.find(OWNER, question)
        took = time.perf_counter() - started

        print(f"{took:.2f} seconds")
        assert found.meaning is MeaningState.USED
        assert found.passages
        assert took < 1.0

    run(work)
