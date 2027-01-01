# Database

Owns the connection to PostgreSQL. It knows nothing about notes or any other feature.

## Public functions

- `Database` in [service.py](service.py): `transaction()`, `snapshot()`,
  `is_reachable()` and `close()`. A transaction saves everything on success and
  nothing on an error. A snapshot only reads, and sees one moment throughout.
- `Job` and `queue_job()` in the same file: queue work for the background worker
  inside an open transaction, so the job exists only if the change does. A job
  can be given a delay, a priority and a lock. Jobs with the same lock run one at
  a time.
- [owned_rows_service.py](owned_rows_service.py): removes every row and job of
  one account. A table is covered if it has `owner_id` or `account_id`, or links
  to one that does.
- `Base` in the same file: the parent of every table class.
- `sqlalchemy_url()` in the same file, used by migrations.

## Rules that must stay true

1. Tables do not live here. Each module owns its own tables.
2. The database address comes from [settings.py](../settings.py).

## Decisions

- An error from a query hides the values sent with it, so that a log never holds
  what was written.
- psycopg is the only database driver, shared with the job queue.
- `queue_job()` hands the transaction's own connection to Procrastinate. That is
  what makes the change and its job one commit.
- psycopg has the LGPL licence. Sonder installs it unchanged as a library.

## Tests

[tests/database](../../tests/database/test_service.py).

## Where to look next

- [How the backend fits together](../../README.md)
- [Migrations](../../migrations/README.md)
