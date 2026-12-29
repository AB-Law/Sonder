"""The parts of Ollama's web API that Sonder sends and reads."""

from typing import Literal

from pydantic import BaseModel, JsonValue

from sonder.ai_gateway.providers import LOCAL_ANSWER_TOKENS

# Ollama's own choice is 4,096 on most graphics cards, which is too short for a
# long note.
CONTEXT_TOKENS = 16_384


class Message(BaseModel):
    role: Literal["system", "user", "assistant"]
    content: str


class Options(BaseModel):
    num_ctx: int = CONTEXT_TOKENS
    temperature: float = 0
    # The longest answer, thinking included.
    num_predict: int = LOCAL_ANSWER_TOKENS


class ShowRequest(BaseModel):
    model: str


class ShowReply(BaseModel):
    """What Ollama knows about a model. A cloud model names where it runs."""

    remote_model: str = ""
    remote_host: str = ""
    error: str = ""


class ChatRequest(BaseModel):
    model: str
    messages: tuple[Message, ...]
    # The JSON shape the answer must have.
    format: dict[str, JsonValue]
    options: Options = Options()
    # Some models think at length first, and can loop without ever answering. One
    # that cannot switch thinking off uses its lowest level.
    think: bool | str = False
    stream: bool = False
    # Text that is too long is an error. Without this, Ollama cuts it silently.
    truncate: bool = False
    shift: bool = False


class EmbedOptions(BaseModel):
    # The most bge-m3 reads at once.
    num_ctx: int = 8_192


class EmbedRequest(BaseModel):
    model: str
    input: tuple[str, ...]
    options: EmbedOptions = EmbedOptions()
    # Text that is too long is an error, as for a chat.
    truncate: bool = False


class EmbedReply(BaseModel):
    embeddings: tuple[tuple[float, ...], ...]
    prompt_eval_count: int = 0


class ChatReply(BaseModel):
    message: Message
    prompt_eval_count: int = 0
    eval_count: int = 0
