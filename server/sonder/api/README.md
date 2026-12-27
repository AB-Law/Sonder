# API

Answers web requests. It checks the input, calls a module and returns a typed reply. It holds no business rules.

## Public functions

- `create_app()` in [app.py](app.py) builds the application.
- `python -m sonder.api.openapi` in [openapi.py](openapi.py) prints the OpenAPI
  description. `make client` turns it into the [web client](../../../web/README.md).
- `GET /health` says the server is running.
- `GET /health/ready` says the database can be reached, or answers 503.

## Rules that must stay true

1. No business rules here. They belong in a feature or knowledge module.
2. A request never waits for AI. Slow work goes to the worker.
3. There is no sign-in yet, so the server must only listen on this computer.

## Decisions

- A route's OpenAPI id is its first tag and its function name, so the client
  gets `healthAlive`. Give every router a tag.
- The app is built by a function, so tests can make their own with a fake database.

## Tests

[tests/api](../../tests/api/test_health.py) covers both health endpoints.
[test_openapi.py](../../tests/api/test_openapi.py) covers the client names.

## Where to look next

- [How the backend fits together](../../README.md)
- [The worker](../worker/README.md)
