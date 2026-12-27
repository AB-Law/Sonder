# Migrations

Every change to the database, applied in order by Alembic. Run `make migrate`.

## Rules that must stay true

1. Never edit a migration that has already run on real data. Add a new one.
2. A migration does the same thing every time it runs on an empty database.

## What is here

- [0001_foundation.py](versions/0001_foundation.py) turns on pgvector and
  creates the job queue's tables.
- [0002_note_tables.py](versions/0002_note_tables.py) creates the tables for
  [notes](../sonder/notes/README.md).
- [0003_account_tables.py](versions/0003_account_tables.py) creates the tables
  for [accounts](../sonder/accounts/README.md).
- [0004_note_owners.py](versions/0004_note_owners.py) gives each note an owner.
- [0005_note_types.py](versions/0005_note_types.py) creates the tables for note
  types and field values.
- [0006_links.py](versions/0006_links.py) creates the table for
  [links](../sonder/graph/README.md).
- [sql/](sql/job_queue_procrastinate_3_12_0.sql) is a copy of the schema from
  Procrastinate 3.12.0 (MIT licence). When upgrading Procrastinate, add a new
  migration with its upgrade scripts. Do not replace this copy.

## Adding one

Name it after its issue, so that two branches never pick the same name. From the
`server` folder, for issue 71:

`uv run alembic revision --rev-id issue71 -m "what changes"`

A second migration for the same issue is `issue71b`. The numbered files keep
their names. Do not add new files to the list above: each file says what it does
in its first line, and a shared list would conflict between branches.

## When another migration merged first

`make check` fails when there are two heads. Merge `origin/main` into your
branch, then run `make migration-reorder`.

A database that already ran your migration in its old place would skip the one
now before it. Never run an unmerged migration on data you care about, and after
reordering, start again with an empty database.
