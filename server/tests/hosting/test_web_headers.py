"""The headers the web server sends with every page (HOST-16)."""

from pathlib import Path

import pytest

WEB = Path(__file__).resolve().parents[3] / "web"
CONFIG = WEB / "nginx.conf"


@pytest.mark.parametrize(
    "header",
    [
        "default-src 'self'",
        "frame-ancestors 'none'",
        'X-Frame-Options "DENY"',
        'X-Content-Type-Options "nosniff"',
        "server_tokens off;",
    ],
)
def test_the_web_server_sends_it(header: str) -> None:
    assert header in CONFIG.read_text()


def test_no_location_drops_the_headers() -> None:
    """One with an add_header of its own inherits none from the server."""
    lines = CONFIG.read_text().splitlines()
    settings = "\n".join(line for line in lines if not line.strip().startswith("#"))
    inside = settings.split("location", 1)[1]

    assert "add_header" not in inside


def test_the_web_server_does_not_run_as_root() -> None:
    lines = (WEB / "Dockerfile").read_text().splitlines()
    last_stage = max(i for i, line in enumerate(lines) if line.startswith("FROM "))
    users = [line.split()[1] for line in lines[last_stage:] if line.startswith("USER ")]

    assert users == ["101"]
