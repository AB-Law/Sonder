"""`python -m evals.space_suggestion`: STOR-4, with your own local model.

Made-up scenes are compared with three made-up stories by the rule in
`sonder.extraction.space_fit`. It fails when a scene with no clear story is given
one, when a scene goes to the wrong story, or when under half of the clear
scenes are placed. It needs the embedding model in Ollama, not a database.
"""

import argparse
import asyncio
import sys
from collections.abc import Sequence
from pathlib import Path
from uuid import UUID, uuid5

from pydantic import BaseModel, ConfigDict

from evals.chosen_models import add_options, embedder_for
from sonder.ai_gateway.service import Embedder, GatewayError
from sonder.extraction.space_fit import likeliest, note_numbers

SCENES = Path(__file__).parent / "spaces" / "scenes.json"
_IDS = UUID(int=0)


class Scene(BaseModel):
    model_config = ConfigDict(frozen=True)

    text: str
    # None for a scene with no clear story.
    story: str | None


class SceneSet(BaseModel):
    model_config = ConfigDict(frozen=True)

    stories: dict[str, tuple[str, ...]]
    new_scenes: tuple[Scene, ...]


def load() -> SceneSet:
    return SceneSet.model_validate_json(SCENES.read_text(encoding="utf-8"))


async def suggest(scenes: SceneSet, embedder: Embedder) -> list[str | None]:
    """The story suggested for each new scene, or None for "not sure"."""
    texts = [text for notes in scenes.stories.values() for text in notes]
    texts += [scene.text for scene in scenes.new_scenes]
    reply = await embedder.embed(tuple(texts))
    numbers = iter([note_numbers([vector]) for vector in reply.vectors])
    names = {uuid5(_IDS, name): name for name in scenes.stories}
    spaces = {
        uuid5(_IDS, name): [made for _ in notes if (made := next(numbers))]
        for name, notes in scenes.stories.items()
    }
    found = [likeliest(note, spaces) if note else None for note in numbers]
    return [None if key is None else names[key] for key in found]


def passed(scenes: SceneSet, answers: Sequence[str | None]) -> bool:
    pairs = list(zip(scenes.new_scenes, answers, strict=True))
    wrong = [a for scene, a in pairs if a is not None and a != scene.story]
    clear = [a for scene, a in pairs if scene.story is not None]
    return not wrong and 2 * sum(a is not None for a in clear) >= len(clear)


def main(arguments: Sequence[str] | None = None) -> int:
    """0 when it passes, 1 when not, 2 when the model cannot be asked."""
    parser = argparse.ArgumentParser(prog="evals.space_suggestion", description=__doc__)
    add_options(parser)
    options = parser.parse_args(arguments)
    scenes = load()
    try:
        embedder = embedder_for(options.embed_name, options.url)
        answers = asyncio.run(suggest(scenes, embedder))
    except GatewayError as error:
        print(f"Could not score: {error}", file=sys.stderr)
        return 2
    for scene, answer in zip(scenes.new_scenes, answers, strict=True):
        print(f"{scene.story or 'not sure'} -> {answer or 'not sure'}: {scene.text}")
    good = passed(scenes, answers)
    print("PASS" if good else "FAIL")
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main())
