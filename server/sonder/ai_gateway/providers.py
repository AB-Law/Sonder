"""What a model provider must do. Each real company or program is one provider."""

from typing import Protocol

from pydantic import BaseModel

from sonder.ai_gateway.schemas import Frozen, TaskName, Usage


class Prompt(Frozen):
    """What a model receives, after the gateway has checked who may read it."""

    task: TaskName
    texts: tuple[str, ...]
    shape: type[BaseModel]


class Reply(Frozen):
    """What a model sent back: JSON that should match the prompt's shape."""

    answer: str
    usage: Usage


class Provider(Protocol):
    @property
    def model(self) -> str:
        """The name recorded for each call."""
        ...

    async def complete(self, prompt: Prompt) -> Reply:
        """Raises ModelUnavailableError when the model cannot be reached."""
        ...
