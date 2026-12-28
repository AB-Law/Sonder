"""Decides where a request may go. No database and no AI calls."""

from collections.abc import Collection

from sonder.ai_gateway.schemas import ModelUnavailableError, NoAiError, Place
from sonder.notes.service import PrivacyLevel


def place_for(levels: Collection[PrivacyLevel], available: Collection[Place]) -> Place:
    """The strictest level wins. Local-only text never goes to the cloud."""
    if PrivacyLevel.NO_AI in levels:
        raise NoAiError
    # Cloud is named only when every level allows it, so anything new or
    # unexpected stays local.
    cloud_allowed = all(level is PrivacyLevel.CLOUD_ALLOWED for level in levels)
    wanted = (Place.CLOUD, Place.LOCAL) if cloud_allowed else (Place.LOCAL,)
    for place in wanted:
        if place in available:
            return place
    raise ModelUnavailableError
