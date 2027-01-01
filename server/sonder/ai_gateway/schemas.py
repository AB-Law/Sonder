"""What goes into the gateway and comes out of it, and why it refuses."""

from datetime import date, datetime
from enum import StrEnum
from typing import Annotated
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    SecretStr,
    StringConstraints,
    WithJsonSchema,
)

from sonder.ai_gateway.runs_on import RunsOn

# A short name for the job, such as "find_people". Its shape keeps note text
# from being passed in, or recorded, under this name.
TaskName = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z_]{0,49}$")]


class Frozen(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class AiRequest(Frozen):
    """What a feature asks for. It names paragraphs and never carries text."""

    task: TaskName
    # Each is a note ID and the ID of one of its paragraphs.
    passages: tuple[tuple[UUID, UUID], ...] = Field(min_length=1)


class Place(StrEnum):
    """Where a model runs."""

    LOCAL = "local"
    CLOUD = "cloud"


class Company(StrEnum):
    ANTHROPIC = "anthropic"
    OPENAI = "openai"


class Embeddings(Frozen):
    """The numbers for each paragraph asked for, and the model that made them."""

    model: str
    vectors: dict[tuple[UUID, UUID], tuple[float, ...]]


class QueryEmbedding(Frozen):
    """The numbers for words that are not in a note, such as a search."""

    model: str
    vector: tuple[float, ...]


class MessageType(StrEnum):
    """The shape of the messages a model server takes."""

    OPENAI = "openai"
    ANTHROPIC = "anthropic"


THINKING_OFF = "off"
# "off", "low", "medium", "high", or the word a model expects.
Thinking = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_-]{1,32}$")]


class CallResult(StrEnum):
    # A cloud call being made, or one that never finished.
    PENDING = "pending"
    ANSWERED = "answered"
    # The model replied, but not in the shape that was asked for.
    INVALID_ANSWER = "invalid_answer"
    FAILED = "failed"


class Usage(Frozen):
    """What one call used. The cost is in millionths of a US dollar."""

    input_tokens: int = Field(default=0, ge=0)
    output_tokens: int = Field(default=0, ge=0)
    cost_microdollars: int = Field(default=0, ge=0)


class AiCall(Frozen):
    """The record of one call. It holds no text and no note IDs."""

    task: TaskName
    model: str
    place: Place
    result: CallResult
    usage: Usage
    created_at: datetime


class ModelChoice(Frozen):
    """The cloud company to use, and its model."""

    company: Company
    # Empty means the company's default model.
    model: str = Field(default="", max_length=64)


class SavedKey(Frozen):
    """All that is ever told about a saved key."""

    company: Company
    last_four: str


class AiSettings(Frozen):
    company: Company
    model: str
    keys: tuple[SavedKey, ...]
    models: tuple[ModelChoice, ...]
    runs_on: RunsOn
    can_choose_where: bool = True


class Spending(Frozen):
    """This month's cloud cost so far, and the most it may be."""

    spent_microdollars: int
    cap_microdollars: int
    # The cap leaves no room for another call, so cloud work waits.
    paused: bool
    resets_on: date


class LocalState(StrEnum):
    RUNNING = "running"
    # The server is not there, or did not answer.
    OFF = "off"
    # The server runs, but does not have the chosen model.
    NO_MODEL = "no_model"
    # The model says it runs elsewhere, so it is not used.
    NOT_LOCAL = "not_local"
    # Sonder cannot check where it runs, and you have not said it is yours.
    NOT_CONFIRMED = "not_confirmed"
    # The address is outside your computer and network, so it counts as cloud.
    OUTSIDE = "outside"


class ServerAddress(Frozen):
    """Where a model server is, and its key if it asks for one."""

    address: str = Field(min_length=1, max_length=300)
    # None keeps the saved key of the same address. Empty removes it. The schema
    # is written out because the web client drops a write-only value otherwise.
    key: Annotated[
        SecretStr | None,
        WithJsonSchema(
            {"anyOf": [{"type": "string", "format": "password"}, {"type": "null"}]}
        ),
    ] = Field(default=None, max_length=500)


class ServerChoice(ServerAddress):
    """The model someone chose to run themselves."""

    message_type: MessageType
    model: str = Field(min_length=1, max_length=200)
    thinking: Thinking = THINKING_OFF
    # "This model runs on my own computer."
    confirmed: bool = False


class LocalStatus(Frozen):
    """The chosen server and whether it can be used now. The key stays in."""

    address: str
    message_type: MessageType
    model: str
    thinking: str
    key_last_four: str
    confirmed: bool
    state: LocalState
    is_ollama: bool = False
    # The model at this address that search by meaning uses. Empty if none.
    search_model: str = ""
    # Not on a hosted server, where the address is not told either.
    can_choose: bool = True


class ServerModels(Frozen):
    models: tuple[str, ...]


class KeyCheckResult(StrEnum):
    WORKS = "works"
    REJECTED = "rejected"
    NO_SUCH_MODEL = "no_such_model"
    UNREACHABLE = "unreachable"
    FAILED = "failed"


class GatewayError(Exception):
    """A request the gateway did not answer. No message holds note text."""


class UnreadablePassageError(GatewayError):
    """A paragraph is gone, or is not this account's."""

    def __init__(self) -> None:
        super().__init__("A paragraph in this request cannot be read.")


class NoAiError(GatewayError):
    """Some of the text is marked "no AI", so no model may receive any of it."""

    def __init__(self) -> None:
        super().__init__("Some of this text may not be read by AI.")


class ModelUnavailableError(GatewayError):
    """No model that may read this text can be reached now. Try again later.

    A provider raises it when its model is off.
    """

    def __init__(self) -> None:
        super().__init__("No model that may read this text is available.")


class ModelTimeoutError(ModelUnavailableError):
    """A company was too slow to answer. It may charge for the call."""


class CapReachedError(ModelUnavailableError):
    """The month's cloud spending cap leaves no room for this call."""

    def __init__(self) -> None:
        GatewayError.__init__(self, "This month's cloud spending cap is reached.")


class NotLocalModelError(ModelUnavailableError):
    """The model does not run here, so it counts as cloud."""

    def __init__(self) -> None:
        GatewayError.__init__(self, "This model is not local.")


class NotLocalAddressError(ModelUnavailableError):
    """The local model's address is not on your own computer or network."""

    def __init__(self) -> None:
        GatewayError.__init__(self, "This address is not local.")


class BadAddressError(GatewayError):
    def __init__(self) -> None:
        super().__init__(
            "This is not an address Sonder can use. One outside your own "
            "network must start with https."
        )


class ModelFailedError(GatewayError):
    def __init__(self) -> None:
        super().__init__("The model could not answer.")


class KeyRejectedError(GatewayError):
    def __init__(self) -> None:
        super().__init__("The company did not accept the API key.")


class NoKeyError(GatewayError):
    def __init__(self) -> None:
        super().__init__("No key is saved for this company.")


class KeyUnreadableError(GatewayError):
    """The secret file is missing or is not the one that locked the key."""

    def __init__(self) -> None:
        super().__init__("The saved key cannot be read. Enter it again.")


class UnknownModelError(GatewayError):
    def __init__(self) -> None:
        super().__init__("This is not a model name of this company.")


class UnpricedModelError(GatewayError):
    """A model whose cost is unknown cannot be held under the cap."""

    def __init__(self) -> None:
        super().__init__("There is no price for this model, so it cannot be used.")


class InvalidAnswerError(GatewayError):
    def __init__(self) -> None:
        super().__init__("The model's answer did not have the expected shape.")
