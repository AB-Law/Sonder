"""Who may read a note. No database and no AI calls."""

from collections.abc import Iterable

from sonder.notes.privacy_schemas import PrivacyLevel, PrivacySetting

# From the most open to the most private.
_STRICTNESS = (
    PrivacyLevel.CLOUD_ALLOWED,
    PrivacyLevel.LOCAL_ONLY,
    PrivacyLevel.NO_AI,
)
_CHOSEN = {
    PrivacySetting.LOCAL_ONLY: PrivacyLevel.LOCAL_ONLY,
    PrivacySetting.CLOUD_ALLOWED: PrivacyLevel.CLOUD_ALLOWED,
    PrivacySetting.NO_AI: PrivacyLevel.NO_AI,
}


def note_level(setting: PrivacySetting, *, journal_or_inbox: bool) -> PrivacyLevel:
    """Journal and Inbox text stays local until that note is opted in."""
    if setting is not PrivacySetting.DEFAULT:
        return _CHOSEN[setting]
    if journal_or_inbox:
        return PrivacyLevel.LOCAL_ONLY
    return PrivacyLevel.CLOUD_ALLOWED


def strictest(levels: Iterable[PrivacyLevel]) -> PrivacyLevel:
    """When texts are combined, the most private one decides."""
    return max(levels, key=_STRICTNESS.index, default=PrivacyLevel.CLOUD_ALLOWED)
