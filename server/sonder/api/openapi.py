"""Writes the API's OpenAPI description, which the web client is made from."""

import json
import sys
from pathlib import Path

from sonder.api.app import create_app


def main() -> None:
    target = Path(sys.argv[1])
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(create_app().openapi(), indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
