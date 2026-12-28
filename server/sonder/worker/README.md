# Worker

Runs slow background jobs, such as the AI work on a saved note, so that writing never waits.

## Public functions

- `run_worker()` in [app.py](app.py) runs queued jobs.
- `python -m sonder.worker` starts it, from [__main__.py](__main__.py).
- [jobs.py](jobs.py) holds the function that runs for each job.

## Rules that must stay true

1. No business rules here. A job calls the module that owns the work.
2. A job must be safe to run twice.
3. A job is saved in the same transaction as the change that caused it.

## Decisions

- Procrastinate keeps the job queue in PostgreSQL, so there is no second server to run.
- "note saved" and "note deleted" only write a log line, so finished jobs are not
  waiting for later features. Those will have to read existing notes.
- "image removed" deletes a deleted picture's file, and is tried 10 times. In
  Docker the worker shares the `files` volume with the API.

## Tests

[tests/worker](../../tests/worker/test_app.py) starts it on a real database. SAVE-6 is in [tests/notes](../../tests/notes/test_jobs.py). Planned: EXTR-4.

## Where to look next

- [How the backend fits together](../../README.md)
- [The job queue's tables](../../migrations/README.md)
