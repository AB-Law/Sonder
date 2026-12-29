"""BACK-1: a backup restored on a clean machine opens, and the counts match.

Runs the real containers, in a Compose project of their own so that `down
--volumes` can never reach the data of a Sonder in use.
"""

import os
import subprocess
import time
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4

import httpx2
import pytest

pytestmark = pytest.mark.restore

REPOSITORY = Path(__file__).resolve().parents[3]
PROJECT = "sonder-restore-test"
# Ports of the test's own, so that it can run while your Sonder does.
API_PORT = "47321"
DB_PORT = "47322"
API = f"http://127.0.0.1:{API_PORT}"
ACCOUNT = {"name": "Test", "email": "test@example.com", "password": "a long test one"}
# The smallest file the app takes for a PNG.
PNG = b"\x89PNG\r\n\x1a\n" + bytes(32)


@dataclass(frozen=True)
class Copy:
    """One Sonder in Docker, with its backups in a folder of the test's own."""

    backups: Path

    def compose(self, *arguments: str, check: bool = True) -> str:
        done = subprocess.run(  # noqa: S603  (fixed words from this file)
            ["docker", "compose", "-p", PROJECT, *arguments],  # noqa: S607
            cwd=REPOSITORY,
            env={
                **os.environ,
                "SONDER_BACKUP_DIR": str(self.backups),
                "SONDER_API_PORT": API_PORT,
                "SONDER_DB_PORT": DB_PORT,
            },
            capture_output=True,
            text=True,
            check=False,
        )
        if check:
            assert done.returncode == 0, done.stdout + done.stderr
        return done.stdout + done.stderr

    def start(self) -> None:
        self.compose("up", "--detach", "--build", "api")
        for _ in range(60):
            try:
                if httpx2.get(f"{API}/health").is_success:
                    return
            except httpx2.TransportError:
                pass
            time.sleep(1)
        pytest.fail(self.compose("logs", "api"))

    def counts(self) -> str:
        """Rows in the tables that a restore brings back as they were."""
        sql = (
            "SELECT (SELECT count(*) FROM account), (SELECT count(*) FROM object), "
            "(SELECT count(*) FROM object_version), (SELECT count(*) FROM image)"
        )
        psql = ("psql", "-U", "sonder", "-d", "sonder", "-qAtc", sql)
        return self.compose("exec", "-T", "db", *psql).strip()

    def backup(self) -> str:
        said = self.compose("run", "--rm", "backup")
        return said.split("Backup written: ")[1].split()[0]


@pytest.fixture
def copy(tmp_path: Path) -> Iterator[Copy]:
    running = Copy(tmp_path)
    running.compose("down", "--volumes")
    try:
        yield running
    finally:
        running.compose("down", "--volumes")


def write_a_note(client: httpx2.Client) -> tuple[str, str]:
    note_id, image_id = str(uuid4()), str(uuid4())
    words = {"type": "text", "text": "Kept through a restore."}
    paragraph = {"type": "paragraph", "attrs": {"id": str(uuid4())}, "content": [words]}
    note = {
        "note_id": note_id,
        "version_id": str(uuid4()),
        "content": {"type": "doc", "content": [paragraph]},
    }
    client.post("/auth/register", json=ACCOUNT).raise_for_status()
    client.post("/notes", json=note).raise_for_status()
    client.put(f"/notes/{note_id}/images/{image_id}", content=PNG).raise_for_status()
    return note_id, image_id


def test_restore_on_a_clean_machine(copy: Copy) -> None:
    copy.start()
    with httpx2.Client(base_url=API) as client:
        note_id, image_id = write_a_note(client)
        note = client.get(f"/notes/{note_id}").json()
    counts = copy.counts()
    name = copy.backup()

    copy.compose("down", "--volumes")
    assert "Counts match" in copy.compose("run", "--rm", "restore", name)
    assert copy.counts() == counts

    copy.start()
    with httpx2.Client(base_url=API) as client:
        credentials = {key: ACCOUNT[key] for key in ("email", "password")}
        client.post("/auth/sign-in", json=credentials).raise_for_status()
        assert client.get(f"/notes/{note_id}").json() == note
        assert client.get(f"/images/{image_id}").content == PNG
        # The files still belong to the user the API runs as, so it can add more.
        second = f"/notes/{note_id}/images/{uuid4()}"
        client.put(second, content=PNG).raise_for_status()


def test_restore_over_data_needs_replace(copy: Copy) -> None:
    copy.start()
    with httpx2.Client(base_url=API) as client:
        note_id, image_id = write_a_note(client)
    name = copy.backup()

    running = copy.compose("run", "--rm", "restore", name, "--replace", check=False)
    assert "Sonder is running" in running
    copy.compose("stop", "api")
    refused = copy.compose("run", "--rm", "restore", name, check=False)
    assert "already has data" in refused

    time.sleep(1)  # Backup names go down to the second.
    copy.compose("run", "--rm", "restore", name, "--replace")
    assert len(list(copy.backups.glob("*.tar"))) == 2

    copy.start()
    with httpx2.Client(base_url=API) as client:
        credentials = {key: ACCOUNT[key] for key in ("email", "password")}
        client.post("/auth/sign-in", json=credentials).raise_for_status()
        assert client.get(f"/images/{image_id}").content == PNG
        assert client.get(f"/notes/{note_id}").is_success
