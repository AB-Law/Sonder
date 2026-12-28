"""A pretend model for tests. It answers as told and keeps what it was sent."""

from sonder.ai_gateway.providers import Prompt, Reply
from sonder.ai_gateway.schemas import Usage


class StandInProvider:
    def __init__(self, model: str, answer: str = "{}") -> None:
        self._model = model
        self._answer = answer
        self.received: list[Prompt] = []

    @property
    def model(self) -> str:
        return self._model

    async def complete(self, prompt: Prompt) -> Reply:
        self.received.append(prompt)
        usage = Usage(input_tokens=sum(len(text.split()) for text in prompt.texts))
        return Reply(answer=self._answer, usage=usage)
