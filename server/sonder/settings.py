"""Settings, read once from the environment where the program starts."""

from pathlib import Path

from pydantic import HttpUrl, PostgresDsn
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
    # Where the images in notes are kept. A relative path starts at the folder
    # the program runs in.
    files_dir: Path = Path("data/files")
    # Unlocks the saved API keys. Keep it out of the database and the backups.
    secret_file: Path = Path("data/secret/ai-keys.key")
    # Ollama, which runs the local model. Only your own computer or network.
    ollama_url: HttpUrl = HttpUrl("http://localhost:11434")
    # Empty means the default local model.
    ollama_model: str = ""
