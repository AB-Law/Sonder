"""Settings, read once from the environment where the program starts."""

from pydantic import PostgresDsn
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Every setting is an environment variable that starts with SONDER_."""

    model_config = SettingsConfigDict(env_prefix="SONDER_", frozen=True)

    # The default matches the database that compose.yaml starts on this computer.
    database_url: PostgresDsn = PostgresDsn(
        "postgresql://sonder:sonder@localhost:5432/sonder"
    )
    # Turn on when the app is served over https. Some browsers drop a secure
    # cookie on a plain http address, even on this computer.
    secure_cookie: bool = False
