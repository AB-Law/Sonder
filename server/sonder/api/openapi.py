"""Prints the API's OpenAPI description, which the web client is made from."""

import json

from sonder.api.app import create_app


def main() -> None:
    print(json.dumps(create_app().openapi(), indent=2))


if __name__ == "__main__":
    main()
