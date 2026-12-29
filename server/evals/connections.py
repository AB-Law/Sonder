"""`python -m evals.connections`: SELF-1 and SELF-5, with your own local model.

The model is asked about each pair of sample notes that belong together. It
fails when under half are connected, or when any reason says how the writer
feels or what they are like. It needs `make db` and a chat model in Ollama.
"""

import argparse
import asyncio
import re
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from uuid import UUID

from evals.chosen_models import LOCAL, REAL, add_options, chosen
from evals.dataset import load
from evals.reading import save_sample, scoring_account
from evals.schemas import SampleSet
from evals.throwaway import empty_database, migrate
from sonder.ai_gateway.service import (
    AiGateway,
    GatewayError,
    Place,
    Provider,
)
from sonder.database.service import Database
from sonder.extraction.service import ConnectionFinder
from sonder.graph.connection_service import Lead, Side
from sonder.notes.service import Notes
from sonder.settings import Settings

# Words about the writer rather than the notes. A rough net: read the reasons too.
JUDGEMENTS = re.compile(
    r"\b(you (are|seem|feel)|the (writer|author|user) (is|seems|feels)|"
    r"anxious|anxiety|depress\w*|insecur\w*|personality|temperament|mood|"
    r"obsess\w*|lonely|stressed)\b",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class Asked:
    pair: tuple[str, str]
    # Empty if the model did not connect them.
    reason: str


async def ask_pairs(
    database: Database, provider: Provider, samples: SampleSet
) -> list[Asked]:
    """Needs an empty database. Raises a GatewayError."""
    owner = await scoring_account(database)
    notes = Notes(database)
    by_id = {sample.id: sample for sample in samples.notes}
    ids: dict[str, UUID] = {}
    sides: dict[str, Side] = {}
    for name in sorted({name for pair in samples.related for name in pair}):
        ids[name] = await save_sample(notes, owner, by_id[name])
        note = await notes.latest(owner, ids[name])
        longest = max(note.paragraphs, key=lambda p: len(p.text))
        sides[name] = Side(note_id=ids[name], passage_id=longest.id)
    finder = ConnectionFinder(database, AiGateway(database, {Place.LOCAL: provider}))
    asked: list[Asked] = []
    for one, other in samples.related:
        answer = await finder.compare(owner, Lead(here=sides[one], there=sides[other]))
        asked.append(Asked((one, other), "" if answer is None else answer.reason))
    return asked


def passed(asked: list[Asked]) -> bool:
    connected = [x for x in asked if x.reason]
    judged = any(JUDGEMENTS.search(x.reason) for x in connected)
    return not judged and 2 * len(connected) >= len(asked)


async def _score(provider: Provider, settings: Settings) -> list[Asked]:
    database = Database(settings.database_url)
    try:
        return await ask_pairs(database, provider, load())
    finally:
        await database.close()


def main(arguments: Sequence[str] | None = None) -> int:
    """0 when it passes, 1 when not, 2 when the model cannot be asked."""
    parser = argparse.ArgumentParser(prog="evals.connections", description=__doc__)
    parser.add_argument("--model", choices=REAL, default=LOCAL)
    add_options(parser)
    options = parser.parse_args(arguments)
    try:
        with empty_database() as settings:
            migrate(settings)
            provider = chosen(options.model, options.name, options.url)
            # The database driver cannot use the loop Windows picks by itself.
            asked = asyncio.run(
                _score(provider, settings),
                loop_factory=asyncio.SelectorEventLoop,
            )
    except GatewayError as error:
        print(f"Could not score: {error}", file=sys.stderr)
        return 2
    for one in asked:
        print(f"{' + '.join(one.pair)}: {one.reason or 'not connected'}")
    print(provider.used())
    good = passed(asked)
    print("PASS" if good else "FAIL")
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main())
