"""The data for who may read a note."""

from enum import StrEnum
from uuid import UUID

from sonder.accounts.service import AccountId
from sonder.notes.schemas import Frozen

# The name of the job that carries PrivacyChanged.
PRIVACY_CHANGED_JOB = "notes.privacy_changed"


class PrivacySetting(StrEnum):
    """What the writer chose for one note."""

    DEFAULT = "default"
    LOCAL_ONLY = "local_only"
    CLOUD_ALLOWED = "cloud_allowed"
    NO_AI = "no_ai"


class PrivacyLevel(StrEnum):
    """Which AI models may read some text."""

    CLOUD_ALLOWED = "cloud_allowed"
    LOCAL_ONLY = "local_only"
    NO_AI = "no_ai"


class PrivacyState(Frozen):
    """What was chosen, and what that means for this note."""

    setting: PrivacySetting
    level: PrivacyLevel


class PrivacyChanged(Frozen):
    """A note may now be read by different models. Nothing of its text goes."""

    owner_id: AccountId
    note_id: UUID
