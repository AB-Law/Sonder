"""What a rebuild is asked and what it tells."""

from datetime import timedelta
from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from sonder.accounts.service import AccountId
from sonder.ai_gateway.service import Company

# The name of the background job that reads the next note into the new set.
REBUILD_JOB = "extraction.rebuild_step"


class Frozen(BaseModel):
    model_config = ConfigDict(frozen=True)


class Choice(StrEnum):
    """What to read with."""

    LOCAL = "local"
    # The company's model. Private notes are still read on this computer.
    CLOUD = "cloud"


class RebuildState(StrEnum):
    NONE = "none"
    READING = "reading"
    # The monthly limit was reached. What is read is kept.
    PAUSED_LIMIT = "paused_limit"
    # No model that may read the next note answers.
    STOPPED = "stopped"
    # Everything is read: compare, then accept or discard.
    READY = "ready"


class RebuildStatus(Frozen):
    state: RebuildState
    choice: Choice | None = None
    done: int = 0
    total: int = 0
    # Notes the model could not read. They are read again after accepting.
    failed: int = 0


class StepKey(Frozen):
    owner: AccountId
    set_id: UUID
    ticket: int


class StepTiming(Frozen):
    """How long the next step waits."""

    cap: timedelta = timedelta(hours=1)
    model_off: timedelta = timedelta(minutes=5)
    failure: timedelta = timedelta(minutes=1)


class LocalOption(Frozen):
    model: str
    notes: int
    # A rough guess, as computers differ.
    minutes: int


class CloudOption(Frozen):
    company: Company
    model: str
    cloud_notes: int
    private_notes: int
    # A rough guess. The monthly limit holds whatever it turns out to be.
    cost_microdollars: int
    left_microdollars: int
    cap_microdollars: int


class RebuildOptions(Frozen):
    local: LocalOption
    # None without a saved key for the chosen company.
    cloud: CloudOption | None


class RebuildError(Exception):
    """The rebuild was not changed."""


class AlreadyRebuildingError(RebuildError):
    def __init__(self) -> None:
        super().__init__("A rebuild is already running.")


class NotReadyError(RebuildError):
    def __init__(self) -> None:
        super().__init__("There are no new results to compare yet.")
