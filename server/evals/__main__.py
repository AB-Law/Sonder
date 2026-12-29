"""`make eval`: score one model, or a file of answers, on the sample notes."""

import argparse
import asyncio
import sys
from collections.abc import Sequence
from pathlib import Path

from pydantic import ValidationError

from evals.dataset import load
from evals.models import MODELS, StandIn
from evals.reading import read_samples
from evals.report import passed, report
from evals.schemas import Answers, SampleSet
from evals.scoring import UnknownNoteError, score
from evals.searching import LEAST_FOUND, found_share, read_places, search_report
from evals.throwaway import empty_database, migrate
from sonder.ai_gateway.service import (
    GatewayError,
    OllamaEmbedder,
    local_model,
)
from sonder.database.service import Database
from sonder.settings import Settings

LOCAL = "local"
SEARCH = "search"


def main(arguments: Sequence[str] | None = None) -> int:
    """0 when the targets are met, 1 when not, 2 when the answers are unusable."""
    parser = argparse.ArgumentParser(prog="evals", description=__doc__)
    chosen = parser.add_mutually_exclusive_group(required=True)
    chosen.add_argument(
        "--model",
        choices=[*StandIn, LOCAL, SEARCH],
        help=f"a pretend model, {LOCAL!r} for yours, or {SEARCH!r} to score "
        "search by meaning (both need `make db`)",
    )
    chosen.add_argument("--answers", type=Path, help="a JSON file of answers")
    options = parser.parse_args(arguments)
    samples = load()
    if options.model == SEARCH:
        return _score_search(samples)
    try:
        result = score(samples, _answers(samples, options.model, options.answers))
    except (OSError, ValidationError, UnknownNoteError, GatewayError) as error:
        print(f"Could not score the answers: {error}", file=sys.stderr)
        return 2
    print(report(result))
    return 0 if passed(result) else 1


def _score_search(samples: SampleSet) -> int:
    try:
        with empty_database() as settings:
            migrate(settings)
            # The model's address comes from your own settings.
            yours = Settings(database_url=settings.database_url)
            # The database driver cannot use the loop Windows picks by itself.
            found = asyncio.run(
                read_places(yours, samples), loop_factory=asyncio.SelectorEventLoop
            )
    except GatewayError as error:
        print(f"Could not score the search: {error}", file=sys.stderr)
        return 2
    print(search_report(found))
    return 0 if found_share(found) >= LEAST_FOUND else 1


def _answers(samples: SampleSet, model: str | None, file: Path | None) -> Answers:
    if file is not None:
        return Answers.model_validate_json(file.read_text(encoding="utf-8"))
    if model == LOCAL:
        return _local_answers(samples)
    return MODELS[StandIn(model)](samples)


def _local_answers(samples: SampleSet) -> Answers:
    with empty_database() as settings:
        migrate(settings)
        # The model's name and address come from your own settings.
        provider = local_model(Settings())
        embedder = OllamaEmbedder(Settings().ollama_url)

        async def read() -> Answers:
            database = Database(settings.database_url)
            try:
                return await read_samples(database, provider, samples, embedder)
            finally:
                await database.close()

        # The database driver cannot use the loop Windows picks by itself.
        return asyncio.run(read(), loop_factory=asyncio.SelectorEventLoop)


if __name__ == "__main__":
    sys.exit(main())
