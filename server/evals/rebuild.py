"""`uv run python -m evals.rebuild`: does reading everything again keep your decisions?

The notes are read, a few items are rejected and merged as you might, then all
are read again into a second set of results and that set is accepted.
"""

import argparse
import asyncio
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from uuid import UUID

from evals.chosen_models import REAL, add_options, chosen
from evals.dataset import names, normal
from evals.reading import save_sample, scoring_account
from evals.schemas import SampleSet
from evals.sets import NoteSet, load_set
from evals.throwaway import empty_database, migrate
from sonder.accounts.service import AccountId
from sonder.ai_gateway.service import (
    AccountModels,
    AiGateway,
    GatewayError,
    InvalidAnswerError,
    Place,
    Provider,
)
from sonder.database.service import Database
from sonder.extraction.linking import ReadAndLink
from sonder.graph.result_set_service import ResultSets, working_in
from sonder.graph.service import Findings, FoundMention, Merging, name_key
from sonder.notes.service import Notes
from sonder.settings import Settings

# How many of each decision to make.
MOST = 3

Name = tuple[str, str]


@dataclass(frozen=True)
class Kept:
    """What became of your decisions."""

    rejected: int
    came_back: int
    merged: int
    undone: int

    @property
    def passed(self) -> bool:
        """Nothing decided proves nothing, so that does not pass."""
        return bool(self.rejected) and not (self.came_back or self.undone)


class ChosenModel(AccountModels):
    """Read with a model of your choosing."""

    def __init__(
        self, database: Database, settings: Settings, provider: Provider
    ) -> None:
        super().__init__(database, settings)
        self._chosen = database, provider

    async def gateway(self, owner: AccountId) -> AiGateway:
        database, provider = self._chosen
        return AiGateway(database, {Place.LOCAL: provider})


class _Run:
    def __init__(
        self, database: Database, owner: AccountId, models: AccountModels
    ) -> None:
        self._owner = owner
        self._findings = Findings(database)
        self._notes = Notes(database)
        self._task = ReadAndLink(database, models)
        self._database = database

    async def read(self, note_ids: Sequence[UUID]) -> None:
        for note_id in note_ids:
            note = await self._notes.latest(self._owner, note_id)
            try:
                store = await self._task.read(self._owner, note)
            except InvalidAnswerError:
                continue
            async with self._database.transaction() as session:
                await store(session)

    async def mentions(self, note_id: UUID) -> tuple[FoundMention, ...]:
        return (await self._findings.of_note(self._owner, note_id)).mentions

    async def reject(self, note_ids: Sequence[UUID]) -> list[tuple[UUID, Name]]:
        """The first item of the first few notes that have one."""
        rejected: list[tuple[UUID, Name]] = []
        for note_id in note_ids:
            found = await self.mentions(note_id)
            if not found or len(rejected) == MOST:
                continue
            first = found[0]
            await self._findings.reject_mention(self._owner, first.mention_id)
            rejected.append((note_id, _name(first)))
        return rejected

    async def merge(
        self, ids: dict[str, UUID], samples: SampleSet
    ) -> list[list[tuple[UUID, Name]]]:
        """Joins items the reading left apart, though the notes mean one thing."""
        seen: dict[str, tuple[UUID, FoundMention]] = {}
        merged: list[list[tuple[UUID, Name]]] = []
        done: set[str] = set()
        for sample in samples.notes:
            for mention in await self.mentions(ids[sample.id]):
                who = next(
                    (
                        item.who
                        for item in sample.items
                        if item.type.value == mention.kind.value
                        and normal(mention.name) in names(item)
                    ),
                    None,
                )
                if who is None or who in done:
                    continue
                note_id, first = seen.setdefault(who, (ids[sample.id], mention))
                if first.entity_id == mention.entity_id or len(merged) == MOST:
                    continue
                await Merging(self._database).merge(
                    self._owner, first.entity_id, mention.entity_id
                )
                done.add(who)
                merged.append(
                    [(note_id, _name(first)), (ids[sample.id], _name(mention))]
                )
        return merged

    async def entities(self, places: Sequence[tuple[UUID, Name]]) -> set[UUID]:
        """The items those names are in those notes now."""
        return {
            mention.entity_id
            for note_id, name in places
            for mention in await self.mentions(note_id)
            if _name(mention) == name
        }


def _name(mention: FoundMention) -> Name:
    return mention.kind.value, name_key(mention.as_name)


async def check(database: Database, models: AccountModels, samples: SampleSet) -> Kept:
    """Needs an empty database. Raises a GatewayError."""
    owner = await scoring_account(database)
    notes = Notes(database)
    ids = {one.id: await save_sample(notes, owner, one) for one in samples.notes}
    run = _Run(database, owner, models)
    await run.read(list(ids.values()))
    # Merged first, so that rejecting does not take away what could be merged.
    merged = await run.merge(ids, samples)
    in_a_merge = {note_id for pair in merged for note_id, _ in pair}
    rejected = await run.reject([i for i in ids.values() if i not in in_a_merge])
    sets = ResultSets(database)
    set_id = await sets.start(owner)
    with working_in(set_id):
        await run.read(list(ids.values()))
    await sets.make_current(owner, set_id)
    came_back = [await run.entities([place]) for place in rejected]
    together = [await run.entities(pair) for pair in merged]
    return Kept(
        rejected=len(rejected),
        came_back=sum(bool(found) for found in came_back),
        merged=len(merged),
        undone=sum(len(found) > 1 for found in together),
    )


def report(kept: Kept) -> str:
    return "\n".join(
        [
            f"Rejected items that came back: {kept.came_back} of {kept.rejected}",
            f"Merges that were undone: {kept.undone} of {kept.merged}",
            "PASS" if kept.passed else "FAIL",
        ]
    )


async def _with_model(
    settings: Settings, provider: Provider, samples: SampleSet
) -> Kept:
    database = Database(settings.database_url)
    try:
        models = ChosenModel(database, settings, provider)
        return await check(database, models, samples)
    finally:
        await database.close()


def main(arguments: Sequence[str] | None = None) -> int:
    """0 when your decisions were kept, 1 when not, 2 when the model failed."""
    parser = argparse.ArgumentParser(prog="evals.rebuild", description=__doc__)
    parser.add_argument("--model", choices=REAL, required=True)
    add_options(parser)
    parser.add_argument("--set", choices=list(NoteSet), default=NoteSet.SAMPLE)
    options = parser.parse_args(arguments)
    samples = load_set(NoteSet(options.set))
    try:
        with empty_database() as settings:
            migrate(settings)
            provider = chosen(options.model, options.name, options.url)
            # The database driver cannot use the loop Windows picks by itself.
            kept = asyncio.run(
                _with_model(settings, provider, samples),
                loop_factory=asyncio.SelectorEventLoop,
            )
            print(provider.used())
    except GatewayError as error:
        print(f"Could not check the rebuild: {error}", file=sys.stderr)
        return 2
    print(report(kept))
    return 0 if kept.passed else 1


if __name__ == "__main__":
    sys.exit(main())
