# Command line

Commands run by hand on the computer that runs Sonder. Like the API, it only
checks input, calls a module and reports back.

## Public commands

- `python -m sonder.cli.reset_password` in
  [reset_password.py](reset_password.py) sets a new password and signs out every
  browser. With Docker:
  `docker compose run --rm api python -m sonder.cli.reset_password`.
  Without it, in `server/`:
  `uv run python -m sonder.cli.reset_password`.

## Rules that must stay true

1. A password is typed at a hidden prompt. It is never an argument, never shown
   and never logged. If the terminal cannot hide typing, nothing happens.
2. The command takes no arguments and does not repeat one back.
3. Whatever it refuses, the old password still works.

## Tests

[tests/cli](../../tests/cli/test_reset_password.py). Test case IDs start with
`ACCT`.

## Where to look next

- [How the backend fits together](../../README.md)
- [Accounts](../accounts/README.md)
