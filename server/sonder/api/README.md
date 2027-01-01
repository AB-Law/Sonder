# API

Answers web requests. It checks the input, calls a module and returns a typed reply. It holds no business rules.

## Public functions

- `create_app()` in [app.py](app.py) builds the application.
- A new feature's routes go in a file of its own in
  [features](features/README.md), found by itself. The `routes_*.py` files hold
  the routes added before that.
- `python -m sonder.api.openapi` in [openapi.py](openapi.py) prints the OpenAPI
  description. `make client` turns it into the [web client](../../../web/README.md).
- Each endpoint file's first lines say what it is for. The page at `/docs` on a
  running Sonder lists every route. Do not list them here.
- A route takes `owner: Owner` from [session.py](session.py) to learn who is
  signed in.

## Rules that must stay true

1. No business rules here. They belong in a feature or knowledge module.
2. A request never waits for AI. Slow work goes to the worker.
3. Every route needs a sign-in unless it is in `PUBLIC_PATHS` in
   [session.py](session.py). The API description at `/docs` is open too,
   except on a [hosted](../../../docs/decisions/0004-hosted-mode.md) server,
   which has none.
4. A reply about bad input never repeats what was sent ([errors.py](errors.py)).
5. A change that a browser sends from another site's page is refused, even one
   under the same domain.

## Decisions

- A route's OpenAPI id is its first tag and its function name, so the client
  gets `healthAlive`. Give every router a tag.
- The sign-in check runs before every route, so a new route is private without
  anyone remembering to protect it.
- The cookie is HttpOnly and SameSite=Strict. `SONDER_SECURE_COOKIE` is for
  https only.
- A route takes `Owner` from [session.py](session.py) to know whose things to
  use. It never reads an owner from the request body or address.
- A request may name the account its screen shows, in the `Sonder-Account`
  header. It is refused if the cookie belongs to another, so an old tab never
  writes into the account that signed in after it.
- A save from a stale version succeeds, and the reply carries the other text as
  `unseen`, so the app can show both.
- Another account's note is answered as not found. Creating one with its ID says
  the ID is taken.
- The app is built by a function, so tests can make their own with a fake database.

## Tests

[tests/api](../../tests/api/test_health.py) covers both health endpoints.
[test_use_limits.py](../../tests/api/test_use_limits.py) covers how much a
hosted account may keep and how often it may call.
[test_other_account.py](../../tests/api/test_other_account.py) tries every route
as a second account (`HOST-16`). A new route is added to its calls.
[test_openapi.py](../../tests/api/test_openapi.py) covers the client names.
[test_sign_in_required.py](../../tests/api/test_sign_in_required.py) checks that
routes are private.
[test_notes.py](../../tests/api/test_notes.py) covers the note routes, including
SAVE-3, stale saves and a second account.
[test_shutdown.py](../../tests/api/test_shutdown.py) covers closing the database
when shutting down fails.

## Where to look next

- [How the backend fits together](../../README.md)
- [The worker](../worker/README.md)
