"""The parts of Ollama's web API that Sonder sends and reads."""

from typing import Literal

from pydantic import BaseModel, JsonValue

# Ollama's own choice is 4,096 on most graphics cards, which is too short for a
# long note.
CONTEXT_TOKENS = 16_384


class Message(BaseModel):
    role: Literal["system", "user", "assistant"]
    content: str


class Options(BaseModel):
    num_ctx: int = CONTEXT_TOKENS
    temperature: float = 0


class ShowRequest(BaseModel):
    model: str


class ShowReply(BaseModel):
    """What Ollama knows about a model. A cloud model names where it runs."""

    remote_model: str = ""
    remote_host: str = ""


class ChatRequest(BaseModel):
    model: str
    messages: tuple[Message, ...]
    # The JSON shape the answer must have.
    format: dict[str, JsonValue]
    options: Options = Options()
    stream: bool = False
    # Text that is too long is an error. Without this, Ollama cuts it silently.
    truncate: bool = False
    shift: bool = False


class ChatReply(BaseModel):
    message: Message
    prompt_eval_count: int = 0
    eval_count: int = 0
