"""HOST-13: the hosted settings open only the web ports, with no default password.

Reads what Compose makes of the two files. Nothing is started. That the ports
really are closed from outside is checked by hand: see hosting/setup.md.
"""

import os
import shutil
import subprocess
from pathlib import Path

import pytest
from pydantic import BaseModel

pytestmark = pytest.mark.skipif(shutil.which("docker") is None, reason="needs Docker")

REPOSITORY = Path(__file__).resolve().parents[3]
PASSWORD = "0123abcd"  # A made-up one.
SETTINGS = {"SONDER_DB_PASSWORD": PASSWORD, "SONDER_DOMAIN": "sonder.example"}


class Port(BaseModel):
    published: str


class Service(BaseModel):
    ports: list[Port] = []
    environment: dict[str, str | None] = {}
    restart: str | None = None
    networks: dict[str, object] = {}


class Network(BaseModel):
    internal: bool = False


class Model(BaseModel):
    services: dict[str, Service]
    networks: dict[str, Network] = {}


def compose(settings: dict[str, str], empty: Path) -> subprocess.CompletedProcess[str]:
    """What `docker compose` sees, without this computer's own settings."""
    own = ("SONDER_", "COMPOSE_", "RESTIC_", "AWS_")
    clean = {k: v for k, v in os.environ.items() if not k.startswith(own)}
    command = ["docker", "compose", "--env-file", str(empty), "--profile", "tools"]
    files = ["-f", "compose.yaml", "-f", "compose.hosted.yaml"]
    return subprocess.run(  # noqa: S603  (fixed words from this file)
        [*command, *files, "config", "--format", "json"],
        cwd=REPOSITORY,
        env={**clean, **settings},
        capture_output=True,
        text=True,
        check=False,
    )


@pytest.fixture
def empty(tmp_path: Path) -> Path:
    path = tmp_path / "env"
    path.write_text("")
    return path


@pytest.fixture
def merged(empty: Path) -> Model:
    done = compose(SETTINGS, empty)
    assert done.returncode == 0, done.stderr
    return Model.model_validate_json(done.stdout)


@pytest.fixture
def hosted(merged: Model) -> dict[str, Service]:
    return merged.services


def test_host_13_only_caddy_publishes_ports(hosted: dict[str, Service]) -> None:
    published = {
        name: {port.published for port in service.ports}
        for name, service in hosted.items()
        if service.ports
    }

    assert published == {"caddy": {"80", "443"}}


def test_the_server_uses_its_own_password(hosted: dict[str, Service]) -> None:
    for name in ("migrate", "api", "worker"):
        environment = hosted[name].environment
        url = environment["SONDER_DATABASE_URL"]
        assert url == f"postgresql://sonder:{PASSWORD}@db:5432/sonder"
        assert environment["SONDER_HOSTED"] == "true"
        assert environment["SONDER_SECURE_COOKIE"] == "true"
    assert hosted["db"].environment["POSTGRES_PASSWORD"] == PASSWORD
    for name in ("backup", "restore"):
        assert hosted[name].environment["PGPASSWORD"] == PASSWORD


def test_only_the_api_takes_a_forwarded_address(hosted: dict[str, Service]) -> None:
    trusted = {
        name: service.environment["FORWARDED_ALLOW_IPS"]
        for name, service in hosted.items()
        if "FORWARDED_ALLOW_IPS" in service.environment
    }

    assert trusted == {"api": "10.0.0.0/8,172.16.0.0/12,192.168.0.0/16"}


@pytest.mark.parametrize("missing", sorted(SETTINGS))
def test_nothing_starts_without_its_settings(missing: str, empty: Path) -> None:
    settings = {k: v for k, v in SETTINGS.items() if k != missing}

    done = compose(settings, empty)

    assert done.returncode != 0
    assert missing in done.stderr


def test_it_starts_again_after_a_restart(hosted: dict[str, Service]) -> None:
    for name in ("db", "api", "worker", "web", "caddy"):
        assert hosted[name].restart == "unless-stopped"


def test_only_the_server_reaches_the_model_for_search(merged: Model) -> None:
    services = merged.services
    joined = {name for name, s in services.items() if "meaning" in s.networks}

    assert joined == {"api", "worker", "meaning"}
    assert set(services["meaning"].networks) == {"meaning"}
    # No way out, so no text can be passed on from it.
    assert merged.networks["meaning"].internal
    for name in ("api", "worker"):
        url = services[name].environment["SONDER_OLLAMA_URL"]
        assert url == "http://meaning:11434"
    for name in ("meaning", "meaning-model"):
        assert services[name].environment["OLLAMA_NO_CLOUD"] == "1"
