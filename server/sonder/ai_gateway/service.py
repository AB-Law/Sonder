"""The public side of the AI gateway."""

from sonder.ai_gateway.gateway import AiGateway
from sonder.ai_gateway.local_models import APPROVED_LOCAL_MODELS, DEFAULT_LOCAL_MODEL
from sonder.ai_gateway.ollama import OllamaProvider
from sonder.ai_gateway.providers import Prompt, Provider, Reply
from sonder.ai_gateway.schemas import (
    AiCall,
    AiRequest,
    CallResult,
    GatewayError,
    InvalidAnswerError,
    ModelFailedError,
    ModelUnavailableError,
    NoAiError,
    NotLocalAddressError,
    NotLocalModelError,
    Place,
    TaskName,
    UnreadablePassageError,
    Usage,
)
from sonder.ai_gateway.stand_in import StandInProvider
from sonder.settings import Settings


def local_model(settings: Settings) -> OllamaProvider:
    """The local model that the settings name."""
    model = settings.ollama_model or DEFAULT_LOCAL_MODEL
    return OllamaProvider(settings.ollama_url, model)


__all__ = [
    "APPROVED_LOCAL_MODELS",
    "DEFAULT_LOCAL_MODEL",
    "AiCall",
    "AiGateway",
    "AiRequest",
    "CallResult",
    "GatewayError",
    "InvalidAnswerError",
    "ModelFailedError",
    "ModelUnavailableError",
    "NoAiError",
    "NotLocalAddressError",
    "NotLocalModelError",
    "OllamaProvider",
    "Place",
    "Prompt",
    "Provider",
    "Reply",
    "StandInProvider",
    "TaskName",
    "UnreadablePassageError",
    "Usage",
    "local_model",
]
