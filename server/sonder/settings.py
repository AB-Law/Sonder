"""Settings, read once from the environment where the program starts."""

from pathlib import Path

from pydantic import Field, HttpUrl, PostgresDsn
from pydantic_settings import BaseSettings, SettingsConfigDict


def _local_database(settings: dict[str, object]) -> PostgresDsn:
    port = settings["db_port"]
    return PostgresDsn(f"postgresql://sonder:sonder@localhost:{port}/sonder")


class Settings(BaseSettings):
    """Every setting is an environment variable that starts with SONDER_."""

    model_config = SettingsConfigDict(env_prefix="SONDER_", frozen=True)

    # Where compose.yaml puts its database on this computer.
    db_port: int = Field(default=47312, ge=1, le=65535)
    database_url: PostgresDsn = Field(default_factory=_local_database)
    # One server that several people use. Off, it allows exactly one account.
    hosted: bool = False
    # What one account can keep on a hosted server, in MB: notes, pictures and
    # waiting imports.
    storage_limit_mb: int = Field(default=2048, ge=1)
    # How long the hosted server's copies away from it are kept. The same name
    # is read by hosting/offsite.sh.
    backup_days: int = Field(default=30, ge=1)
    # Where the privacy page sends questions, such as an email address.
    contact: str = ""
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
    # What "localhost" in a typed address means. Docker needs another name.
    host_alias: str = ""
