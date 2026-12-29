# API

Answers web requests. It checks the input, calls a module and returns a typed reply. It holds no business rules.

## Public functions

- `create_app()` in [app.py](app.py) builds the application.
- A route is added in its area's file, so that `app.py` rarely changes:
  [writing](routes_writing.py), [knowledge](routes_knowledge.py),
  [spaces](routes_spaces.py), [library](routes_library.py) or
  [AI](routes_ai.py).
- `python -m sonder.api.openapi` in [openapi.py](openapi.py) prints the OpenAPI
  description. `make client` turns it into the [web client](../../../web/README.md).
- `GET /health` says the server is running.
- `GET /health/ready` says the database can be reached, or answers 503.
- Under `/auth` ([accounts.py](accounts.py)): `GET /registration`,
  `POST /register`, `POST /sign-in`, `POST /sign-out` and `GET /me`.
- `GET` and `PUT /preferences` ([preferences.py](preferences.py)): the theme and
  time zone of whoever is signed in.
- Under `/notes` ([notes.py](notes.py)): `POST /notes` creates, `GET /{note_id}`
  reads the newest text, `POST /{note_id}/versions` saves and
  `GET /{note_id}/versions/{version_id}` reads an earlier text.
- Two versions ([conflicts.py](conflicts.py)): `GET /notes/{note_id}/conflict`
  gives the pair to choose between, or nothing, and `POST` records the choice.
- Inbox ([inbox.py](inbox.py)): `POST /inbox` captures a thought, `GET /inbox`
  lists those waiting and `POST /inbox/{note_id}/sort` moves one to the Library,
  and into a space if `space_id` is sent.
- Note types ([note_types.py](note_types.py)): `GET` and `POST /note-types`,
  `POST /note-types/{type_id}/fields`, `GET` and `PATCH
  /notes/{note_id}/properties`, and `PUT /notes/{note_id}/type`.
- Daily pages ([daily_pages.py](daily_pages.py)): `PUT /daily-pages/today` and
  `PUT /daily-pages/{date}` give that day's page, making it the first time.
- Links ([links.py](links.py)): `POST /links`, `PATCH` and `DELETE
  /links/{link_id}`, `GET /notes/{note_id}/links` and
  `GET /notes/{note_id}/backlinks`.
- Map positions ([maps.py](maps.py)): `GET /notes/{note_id}/map` and
  `PUT /notes/{note_id}/map/{box_note_id}`.
- Spaces ([spaces.py](spaces.py)): `GET` and `POST /spaces`, `GET` and `DELETE
  /spaces/{space_id}`, `PUT /spaces/{space_id}/switches`,
  `GET /spaces/{space_id}/overview`, `PUT /spaces/{space_id}/blocks`,
  `GET /spaces/{space_id}/notes`, `PUT` and `DELETE
  /spaces/{space_id}/notes/{note_id}`, and `GET /notes/{note_id}/spaces`.
- Export ([export.py](export.py)): `GET /export/markdown` and `GET /export/json`
  download everything as a zip.
- AI ([ai.py](ai.py)): `GET` and `PUT /ai/settings` choose the cloud model,
  `PUT` and `DELETE /ai/keys/{company}` save and remove a key, and
  `POST /ai/keys/{company}/test` tries it. A key is never sent back.
- Search ([search.py](search.py)): `POST /search`. It is a POST so that the
  words are not written into access logs.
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
- A route takes `Owner` from [session.py](session.py) to know whose things to
  use. It never reads an owner from the request body or address.
- A save from a stale version succeeds, and the reply carries the other text as
  `unseen`, so the app can show both.
- Another account's note is answered as not found. Creating one with its ID says
  the ID is taken.
- The app is built by a function, so tests can make their own with a fake database.

## Tests

[tests/api](../../tests/api/test_health.py) covers both health endpoints.
[test_openapi.py](../../tests/api/test_openapi.py) covers the client names.
[test_sign_in_required.py](../../tests/api/test_sign_in_required.py) checks that
routes are private.
[test_notes.py](../../tests/api/test_notes.py) covers the note routes, including
SAVE-3, stale saves and a second account.

## Where to look next

- [How the backend fits together](../../README.md)
- [The worker](../worker/README.md)
