# API

Answers web requests. It checks the input, calls a module and returns a typed reply. It holds no business rules.

## Public functions

- `create_app()` in [app.py](app.py) builds the application.
- `python -m sonder.api.openapi` in [openapi.py](openapi.py) prints the OpenAPI
  description. `make client` turns it into the [web client](../../../web/README.md).
- `GET /health` says the server is running.
- `GET /health/ready` says the database can be reached, or answers 503.
- Under `/auth` ([accounts.py](accounts.py)): `GET /registration`,
  `POST /register`, `POST /sign-in`, `POST /sign-out` and `GET /me`.
- Note types ([note_types.py](note_types.py)): `GET` and `POST /note-types`,
  `POST /note-types/{type_id}/fields`, `GET` and `PATCH
  /notes/{note_id}/properties`, and `PUT /notes/{note_id}/type`.
- A route takes `owner: Owner` from [session.py](session.py) to learn who is
  signed in.

## Rules that must stay true

1. No business rules here. They belong in a feature or knowledge module.
2. A request never waits for AI. Slow work goes to the worker.
3. Every route needs a sign-in unless it is in `PUBLIC_PATHS` in
   [session.py](session.py). The API description at `/docs` is open too.
4. A reply about bad input never repeats what was sent ([errors.py](errors.py)).

## Decisions

- A route's OpenAPI id is its first tag and its function name, so the client
  gets `healthAlive`. Give every router a tag.
- The sign-in check runs before every route, so a new route is private without
  anyone remembering to protect it.
- The cookie is HttpOnly and SameSite=Strict. `SONDER_SECURE_COOKIE` is for
  https only.
- The app is built by a function, so tests can make their own with a fake database.

## Tests

[tests/api](../../tests/api/test_health.py) covers both health endpoints.
[test_openapi.py](../../tests/api/test_openapi.py) covers the client names.
[test_sign_in_required.py](../../tests/api/test_sign_in_required.py) checks that
routes are private.

## Where to look next

- [How the backend fits together](../../README.md)
- [The worker](../worker/README.md)
