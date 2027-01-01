"""Where an account chose to have its notes read."""

from enum import StrEnum

from pydantic import BaseModel, ConfigDict


class RunsOn(StrEnum):
    COMPUTER = "computer"
    # With a company's model.
    CLOUD = "cloud"
    # With a server of your own that is outside your network.
    OWN_SERVER = "own_server"


class RunsOnChoice(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    runs_on: RunsOn
