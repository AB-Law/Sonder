"""What is kept about a model server someone chose, and how one is called."""

from pydantic import SecretStr

from sonder.ai_gateway.schemas import THINKING_OFF, Frozen, MessageType


class Access(Frozen):
    """How to call a server. One outside your own computer must say so."""

    key: SecretStr | None = None
    thinking: str = THINKING_OFF
    outside: bool = False


class Server(Frozen):
    address: str
    message_type: MessageType = MessageType.OPENAI
    model: str
    thinking: str = THINKING_OFF
    confirmed: bool = False
    locked_key: bytes | None = None
    key_last_four: str = ""
