# Command line

Commands run by hand on the computer that runs Sonder. Like the API, it only
checks input, calls a module and reports back.

## Public commands

Each command says which account it acts on. With several accounts
([hosted mode](../../../docs/decisions/0004-hosted-mode.md)), add
`--account <email>`.

- `python -m sonder.cli.reset_password` in
  [reset_password.py](reset_password.py) sets a new password and signs the account
  out of every browser. With Docker:
  `docker compose run --rm api python -m sonder.cli.reset_password`.
  Without it, in `server/`:
  `uv run python -m sonder.cli.reset_password`.
- `python -m sonder.cli.invite` in [invite.py](invite.py) makes a single-use
  invitation to a hosted server. It lasts 7 days, or `--days <number>` up to 30.
  It acts on no account. Run it the same two ways as `reset_password`.
- `python -m sonder.cli.import_json <file.zip>` in
  [import_json.py](import_json.py) loads a JSON export into an empty account. See
  [how to run it](../library/export.md#load-it-again).
- `python -m sonder.cli.queue_ai` in [queue_ai.py](queue_ai.py) queues
  [AI work](../extraction/README.md) on every note, and failed jobs again. Run
  it the same two ways as `reset_password`.

## Rules that must stay true

1. A password is typed at a hidden prompt. It is never an argument, never shown
   and never logged. If the terminal cannot hide typing, nothing happens.
2. `reset_password` takes only `--account`, and repeats no argument back.
3. Whatever it refuses, the old password still works.

## Tests

[tests/cli](../../tests/cli/test_reset_password.py), with `ACCT` test case IDs.
The import is tested in [tests/library](../../tests/library/test_import.py).

## Where to look next

- [How the backend fits together](../../README.md)
- [Accounts](../accounts/README.md)
