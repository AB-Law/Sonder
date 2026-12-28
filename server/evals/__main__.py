"""`make eval`: score one model, or a file of answers, on the sample notes."""

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from pydantic import ValidationError

from evals.dataset import load
from evals.models import MODELS, StandIn
from evals.report import passed, report
from evals.schemas import Answers, SampleSet
from evals.scoring import UnknownNoteError, score


def main(arguments: Sequence[str] | None = None) -> int:
    """0 when the targets are met, 1 when not, 2 when the answers are unusable."""
    parser = argparse.ArgumentParser(prog="evals", description=__doc__)
    chosen = parser.add_mutually_exclusive_group(required=True)
    chosen.add_argument("--model", type=StandIn, choices=list(StandIn))
    chosen.add_argument("--answers", type=Path, help="a JSON file of answers")
    options = parser.parse_args(arguments)
    samples = load()
    try:
        result = score(samples, _answers(samples, options.model, options.answers))
    except (OSError, ValidationError, UnknownNoteError) as error:
        print(f"Could not score the answers: {error}", file=sys.stderr)
        return 2
    print(report(result))
    return 0 if passed(result) else 1


def _answers(samples: SampleSet, model: StandIn | None, file: Path | None) -> Answers:
    if file is not None:
        return Answers.model_validate_json(file.read_text(encoding="utf-8"))
    return MODELS[model or StandIn.SILENT](samples)


if __name__ == "__main__":
    sys.exit(main())
