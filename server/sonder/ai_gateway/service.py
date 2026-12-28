"""The public side of the AI gateway."""

from sonder.ai_gateway.cloud_models import DEFAULT_CLOUD_MODELS
from sonder.ai_gateway.cloud_settings import CloudSettings
from sonder.ai_gateway.gateway import AiGateway
from sonder.ai_gateway.key_vault import KeyVault
from sonder.ai_gateway.local_models import APPROVED_LOCAL_MODELS, DEFAULT_LOCAL_MODEL
from sonder.ai_gateway.ollama import OllamaProvider
from sonder.ai_gateway.providers import Prompt, Provider, Reply
from sonder.ai_gateway.schemas import (
    AiCall,
    AiRequest,
    AiSettings,
    CallResult,
    Company,
    GatewayError,
    InvalidAnswerError,
    KeyCheckResult,
    KeyRejectedError,
    KeyUnreadableError,
    ModelChoice,
    ModelFailedError,
    ModelUnavailableError,
    NoAiError,
    NoKeyError,
    NotLocalAddressError,
    NotLocalModelError,
    Place,
    SavedKey,
    TaskName,
    UnknownModelError,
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
    "DEFAULT_CLOUD_MODELS",
    "DEFAULT_LOCAL_MODEL",
    "AiCall",
    "AiGateway",
    "AiRequest",
    "AiSettings",
    "CallResult",
    "CloudSettings",
    "Company",
    "GatewayError",
    "InvalidAnswerError",
    "KeyCheckResult",
    "KeyRejectedError",
    "KeyUnreadableError",
    "KeyVault",
    "ModelChoice",
    "ModelFailedError",
    "ModelUnavailableError",
    "NoAiError",
    "NoKeyError",
    "NotLocalAddressError",
    "NotLocalModelError",
    "OllamaProvider",
    "Place",
    "Prompt",
    "Provider",
    "Reply",
    "SavedKey",
    "StandInProvider",
    "TaskName",
    "UnknownModelError",
    "UnreadablePassageError",
    "Usage",
    "local_model",
]
