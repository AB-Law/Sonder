"""`python -m evals.shortlist`: do notes that belong together get compared at all?

The app compares a note with five others at most, so a pair that is not among
them is never found. This counts the listed pairs that are. It needs bge-m3, and
is free unless `--model` is given, which then compares them too. See trying.md.
"""

import argparse
import asyncio
import json
import sys
from collections.abc import Awaitable, Callable, Mapping, Sequence
from pathlib import Path
from uuid import UUID

from evals.chosen_models import REAL, Measured, add_options, chosen, embedder_for
from evals.reading import save_sample, scoring_account
from evals.relating import prepare, related_pairs
from evals.report import LEAST_RELATED_FOUND, related_share
from evals.schemas import Answers, SampleSet
from evals.scoring import score
from evals.sets import NoteSet, load_set
from evals.throwaway import empty_database, migrate
from sonder.accounts.service import AccountId
from sonder.ai_gateway.service import (
    AiGateway,
    AiRequest,
    Embedder,
    GatewayError,
    Place,
    Provider,
)
from sonder.database.service import Database
from sonder.extraction.related_candidates import (
    MOST_COMPARED,
    Candidate,
    Candidates,
    long_enough,
)
from sonder.notes.service import Notes

# Every note the app would compare with one, had it no limit, best first.
Ranked = dict[str, tuple[tuple[str, float], ...]]
Choose = Callable[[Sequence[tuple[str, float]]], list[str]]
Pairs = tuple[tuple[str, str], ...]


async def ranked_notes(
    database: Database, embedder: Embedder, samples: SampleSet
) -> Ranked:
    """In the app's own order. Needs an empty database. Raises a GatewayError."""
    owner = await scoring_account(database)
    notes = Notes(database)
    ids = {s.id: await save_sample(notes, owner, s) for s in samples.notes}
    gateway = AiGateway(database, {}, embedder)
    await prepare(database, gateway, owner, samples, ids)
    called = {note_id: sample for sample, note_id in ids.items()}
    return {
        sample: tuple(
            (called[c.there[0]], c.similarity)
            for c in await _all_near(database, gateway, owner, note_id)
        )
        for sample, note_id in ids.items()
    }


async def _all_near(
    database: Database, gateway: AiGateway, owner: AccountId, note_id: UUID
) -> list[Candidate]:
    """Asks for the next few until there are no more."""
    note = await Notes(database).latest(owner, note_id)
    passages = tuple((note_id, p.id) for p in note.paragraphs if long_enough(p.text))
    if not passages:
        return []
    made = await gateway.embed(owner, AiRequest(task="relate_notes", passages=passages))
    candidates = Candidates(database)
    found: list[Candidate] = []
    while more := await candidates.of_note(
        owner, note_id, made, {c.there[0] for c in found}
    ):
        found += more
    return found


async def compared(
    database: Database, provider: Provider, embedder: Embedder, samples: SampleSet
) -> Pairs:
    """The pairs the model connects, as the app would. Reads nothing else."""
    owner = await scoring_account(database)
    notes = Notes(database)
    ids = {s.id: await save_sample(notes, owner, s) for s in samples.notes}
    gateway = AiGateway(database, {Place.LOCAL: provider}, embedder)
    return await related_pairs(database, gateway, owner, samples, ids)


def as_now(near: Sequence[tuple[str, float]]) -> list[str]:
    return [name for name, _ in near[:MOST_COMPARED]]


def closest(near: Sequence[tuple[str, float]]) -> list[str]:
    return as_now(sorted(near, key=lambda x: -x[1]))


def mixed(near: Sequence[tuple[str, float]]) -> list[str]:
    """The three closest of any kind, then the app's own first choices."""
    names = [*closest(near)[:3], *(name for name, _ in near)]
    return list(dict.fromkeys(names))[:MOST_COMPARED]


def no_limit(near: Sequence[tuple[str, float]]) -> list[str]:
    return [name for name, _ in near]


WAYS: Mapping[str, Choose] = {
    "as the app does now": as_now,
    "the five closest": closest,
    "three closest, then as now": mixed,
    "with no limit": no_limit,
}


def reached(
    pairs: Sequence[tuple[str, str]], ranked: Ranked, choose: Choose
) -> list[tuple[str, str]]:
    """Pairs compared from either side."""
    picked = {name: set(choose(near)) for name, near in ranked.items()}
    return [(a, b) for a, b in pairs if b in picked[a] or a in picked[b]]


def listed(*, kept_aside: bool) -> SampleSet:
    """The notes to compare, with the pairs to look for.

    Most pairs of the notes kept aside have one end among the others. So those
    are looked for among all the notes.
    """
    if not kept_aside:
        return load_set(NoteSet.YEAR)
    aside = {note.id for note in load_set(NoteSet.YEAR, kept_aside=True).notes}
    whole = load_set(NoteSet.YEAR, whole=True)
    pairs = tuple(pair for pair in whole.related if aside & set(pair))
    return whole.model_copy(update={"related": pairs})


def _run[Result](work: Callable[[Database], Awaitable[Result]]) -> Result:
    with empty_database() as settings:
        migrate(settings)

        async def run() -> Result:
            database = Database(settings.database_url)
            try:
                return await work(database)
            finally:
                await database.close()

        # The database driver cannot use the loop Windows picks by itself.
        return asyncio.run(run(), loop_factory=asyncio.SelectorEventLoop)


def _count(samples: SampleSet, embedder: Embedder, file: Path | None) -> None:
    ranked = _run(lambda database: ranked_notes(database, embedder, samples))
    if file is not None:
        file.write_text(json.dumps(ranked), encoding="utf-8")
    total = len(samples.related)
    for name, choose in WAYS.items():
        found = reached(samples.related, ranked, choose)
        print(f"{name:<28}{len(found):>4} of {total} pairs ({len(found) / total:.0%})")
    missed = set(samples.related) - set(reached(samples.related, ranked, as_now))
    print("Not compared now:", ", ".join(f"{a}+{b}" for a, b in sorted(missed)))


def _compare(
    samples: SampleSet, provider: Measured, embedder: Embedder, file: Path
) -> None:
    pairs = _run(lambda database: compared(database, provider, embedder, samples))
    answers = Answers(related=pairs)
    file.write_text(answers.model_dump_json(indent=1), encoding="utf-8")
    result = score(samples, answers)
    print(provider.used())
    share = related_share(result)
    met = "PASS" if share >= LEAST_RELATED_FOUND else "FAIL"
    print(f"{met}  At least 60% of related notes found: {share:.0%}")
    print(f"Found {result.related.found}, and {result.related.wrong} not listed")


def main(arguments: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="evals.shortlist", description=__doc__)
    parser.add_argument("--model", choices=REAL, help="also ask it about each pair")
    add_options(parser)
    parser.add_argument("--kept-aside", action="store_true")
    parser.add_argument("--save", type=Path, help="where the pairs go")
    options = parser.parse_args(arguments)
    if options.model and options.save is None:
        parser.error("--model needs --save")
    samples = listed(kept_aside=options.kept_aside)
    embedder = embedder_for(options.embed_name, options.url)
    try:
        if options.model:
            provider = chosen(options.model, options.name, options.url)
            _compare(samples, provider, embedder, options.save)
        else:
            _count(samples, embedder, options.save)
    except GatewayError as error:
        print(f"Could not compare the notes: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
