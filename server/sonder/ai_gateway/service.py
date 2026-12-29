"""The public side of the AI gateway."""

from sonder.ai_gateway.account_models import AccountModels
from sonder.ai_gateway.cloud import CloudProvider
from sonder.ai_gateway.cloud_models import DEFAULT_CLOUD_MODELS
from sonder.ai_gateway.cloud_settings import CloudSettings
from sonder.ai_gateway.gateway import AiGateway
from sonder.ai_gateway.key_vault import KeyVault
from sonder.ai_gateway.lm_studio import LmStudioEmbedder, LmStudioProvider
from sonder.ai_gateway.local_models import (
    APPROVED_LOCAL_MODELS,
    DEFAULT_LOCAL_MODEL,
    EMBEDDING_MODEL,
)
from sonder.ai_gateway.local_settings import LocalSettings
from sonder.ai_gateway.ollama import OllamaProvider
from sonder.ai_gateway.ollama_embedder import OllamaEmbedder
from sonder.ai_gateway.prices import Price, prices_of
from sonder.ai_gateway.providers import Embedder, Prompt, Provider, Reply, Vectors
from sonder.ai_gateway.schemas import (
    AiCall,
    AiRequest,
    AiSettings,
    CallResult,
    CapReachedError,
    Company,
    Embeddings,
    GatewayError,
    InvalidAnswerError,
    KeyCheckResult,
    KeyRejectedError,
    KeyUnreadableError,
    LocalState,
    LocalStatus,
    ModelChoice,
    ModelFailedError,
    ModelTimeoutError,
    ModelUnavailableError,
    NoAiError,
    NoKeyError,
    NotLocalAddressError,
    NotLocalModelError,
    Place,
    QueryEmbedding,
    SavedKey,
    Spending,
    TaskName,
    UnknownModelError,
    UnpricedModelError,
    UnreadablePassageError,
    Usage,
)
from sonder.ai_gateway.stand_in import StandInEmbedder, StandInProvider
from sonder.settings import Settings


def local_model(settings: Settings) -> OllamaProvider:
    """The local model that the settings name."""
    model = settings.ollama_model or DEFAULT_LOCAL_MODEL
    return OllamaProvider(settings.ollama_url, model)


__all__ = [
    "APPROVED_LOCAL_MODELS",
    "DEFAULT_CLOUD_MODELS",
    "DEFAULT_LOCAL_MODEL",
    "EMBEDDING_MODEL",
    "AccountModels",
    "AiCall",
    "AiGateway",
    "AiRequest",
    "AiSettings",
    "CallResult",
    "CapReachedError",
    "CloudProvider",
    "CloudSettings",
    "Company",
    "Embedder",
    "Embeddings",
    "GatewayError",
    "InvalidAnswerError",
    "KeyCheckResult",
    "KeyRejectedError",
    "KeyUnreadableError",
    "KeyVault",
    "LmStudioEmbedder",
    "LmStudioProvider",
    "LocalSettings",
    "LocalState",
    "LocalStatus",
    "ModelChoice",
    "ModelFailedError",
    "ModelTimeoutError",
    "ModelUnavailableError",
    "NoAiError",
    "NoKeyError",
    "NotLocalAddressError",
    "NotLocalModelError",
    "OllamaEmbedder",
    "OllamaProvider",
    "Place",
    "Price",
    "Prompt",
    "Provider",
    "QueryEmbedding",
    "Reply",
    "SavedKey",
    "Spending",
    "StandInEmbedder",
    "StandInProvider",
    "TaskName",
    "UnknownModelError",
    "UnpricedModelError",
    "UnreadablePassageError",
    "Usage",
    "Vectors",
    "local_model",
    "prices_of",
]
