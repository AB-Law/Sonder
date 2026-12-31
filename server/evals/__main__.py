"""`make eval`: score one model, or a file of answers, on a set of notes."""

import argparse
import asyncio
import sys
from collections.abc import Sequence
from pathlib import Path

from pydantic import ValidationError

from evals.asking import Asking, AskingScore, asking_report, load_questions
from evals.chosen_models import (
    LOCAL,
    REAL,
    add_options,
    chosen,
    embedder_for,
)
from evals.contradictions import score_contradictions
from evals.models import MODELS, StandIn
from evals.reading import read_samples
from evals.report import passed, report
from evals.schemas import Answers, SampleSet
from evals.scoring import UnknownNoteError, score
from evals.searching import LEAST_FOUND, found_share, read_places, search_report
from evals.sets import NoteSet, load_set
from evals.throwaway import empty_database, migrate
from evals.topic_views import score_topic_views
from sonder.ai_gateway.service import AccountModels, Embedder, GatewayError
from sonder.assistant.answer_schemas import AskRefusedError
from sonder.database.service import Database
from sonder.settings import Settings

SEARCH = "search"
ASSISTANT = "assistant"
VIEWS = "views"
CONTRADICTIONS = "contradictions"


def main(arguments: Sequence[str] | None = None) -> int:
    """0 when the targets are met, 1 when not, 2 when the answers are unusable."""
    parser = argparse.ArgumentParser(prog="evals", description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument(
        "--model",
        choices=[*StandIn, *REAL, SEARCH, ASSISTANT, VIEWS, CONTRADICTIONS],
        help=f"a pretend model, {LOCAL!r} for yours, another real one, or "
        f"{SEARCH!r} to score search by meaning, {ASSISTANT!r} to score answers "
        f"with quotes, {VIEWS!r} for views on a topic by date, {CONTRADICTIONS!r} "
        "for clashes between canon notes (all but pretend need `make db`)",
    )
    source.add_argument("--answers", type=Path, help="a JSON file of answers")
    add_options(parser)
    parser.add_argument(
        "--set",
        choices=list(NoteSet),
        default=NoteSet.SAMPLE,
        help="which notes: the 40 samples, a made-up year, or LitBank passages",
    )
    parser.add_argument(
        "--kept-aside",
        action="store_true",
        help="only the notes held back to confirm a result",
    )
    parser.add_argument("--save", type=Path, help="keep the answers in this file")
    parser.add_argument(
        "--related",
        action="store_true",
        help=f"also score related notes, which {LOCAL!r} always does",
    )
    options = parser.parse_args(arguments)
    chosen_set = NoteSet(options.set)
    if options.kept_aside and chosen_set is NoteSet.SAMPLE:
        parser.error("the sample notes have none kept aside")
    if options.model == SEARCH:
        named = options.embed_name
        embedder = embedder_for(named, options.url) if named else None
        # Search is not tuned by prompts, so it looks through every note.
        return _score_search(load_set(chosen_set, whole=True), embedder)
    if options.model == ASSISTANT:
        # The questions were written for the sample notes.
        return _score_asking(load_set(NoteSet.SAMPLE))
    if options.model == VIEWS:
        return score_topic_views()
    if options.model == CONTRADICTIONS:
        return score_contradictions()
    samples = load_set(chosen_set, kept_aside=options.kept_aside)
    try:
        answers = _answers(samples, options)
        if options.save is not None:
            save(answers, options.save)
        result = score(samples, answers)
    except (OSError, ValidationError, UnknownNoteError, GatewayError) as error:
        print(f"Could not score the answers: {error}", file=sys.stderr)
        return 2
    print(report(result))
    return 0 if passed(result) else 1


def save(answers: Answers, file: Path) -> None:
    file.write_text(answers.model_dump_json(indent=1), encoding="utf-8")


def _score_search(samples: SampleSet, embedder: Embedder | None) -> int:
    if not samples.searches:
        print("This set has no searches.", file=sys.stderr)
        return 2
    try:
        with empty_database() as settings:
            migrate(settings)
            # The model's address comes from your own settings.
            yours = Settings(database_url=settings.database_url)
            # The database driver cannot use the loop Windows picks by itself.
            found = asyncio.run(
                read_places(yours, samples, embedder),
                loop_factory=asyncio.SelectorEventLoop,
            )
    except GatewayError as error:
        print(f"Could not score the search: {error}", file=sys.stderr)
        return 2
    print(search_report(samples.searches, found))
    return 0 if found_share(found) >= LEAST_FOUND else 1


def _score_asking(samples: SampleSet) -> int:
    try:
        with empty_database() as settings:
            migrate(settings)
            yours = Settings(database_url=settings.database_url)
            # The database driver cannot use the loop Windows picks by itself.
            scores = asyncio.run(
                _ask_questions(yours, samples),
                loop_factory=asyncio.SelectorEventLoop,
            )
    except (GatewayError, AskRefusedError) as error:
        print(f"Could not score the answers: {error}", file=sys.stderr)
        return 2
    print(asking_report(scores))
    return 0 if all(score.passed() for score in scores) else 1


async def _ask_questions(
    settings: Settings, samples: SampleSet
) -> tuple[AskingScore, ...]:
    database = Database(settings.database_url)
    try:
        asking = Asking(database, AccountModels(database, settings))
        return await asking.run(samples, load_questions())
    finally:
        await database.close()


def _answers(samples: SampleSet, options: argparse.Namespace) -> Answers:
    file: Path | None = options.answers
    model: str | None = options.model
    if file is not None:
        return Answers.model_validate_json(file.read_text(encoding="utf-8"))
    if model in REAL:
        return _read_answers(samples, model, options)
    return MODELS[StandIn(model)](samples)


def _read_answers(
    samples: SampleSet, choice: str, options: argparse.Namespace
) -> Answers:
    with empty_database() as settings:
        migrate(settings)
        provider = chosen(choice, options.name, options.url)
        embedder = None
        if choice == LOCAL or options.related or options.embed_name:
            embedder = embedder_for(options.embed_name, options.url)

        async def read() -> Answers:
            database = Database(settings.database_url)
            try:
                return await read_samples(database, provider, samples, embedder)
            finally:
                await database.close()

        # The database driver cannot use the loop Windows picks by itself.
        answers = asyncio.run(read(), loop_factory=asyncio.SelectorEventLoop)
        print(provider.used())
        if embedder is None:
            print("Related notes were not scored.")
        return answers


if __name__ == "__main__":
    sys.exit(main())
