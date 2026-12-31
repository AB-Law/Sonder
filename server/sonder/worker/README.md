# Worker

Runs slow background jobs, such as the AI work on a saved note, so that writing never waits.

## Public functions

- `run_worker()` in [app.py](app.py) runs queued jobs. As it starts, it queues
  waiting AI work again, and every account's
  [copies](../extraction/README.md#add-a-task) that are missing or out of date, and any unfinished
  [rebuild](../extraction/rebuild.md). Tests pass it a `transport` that leads to
  pretend models.
- `python -m sonder.worker` starts it, from [__main__.py](__main__.py).
- [jobs.py](jobs.py) holds the function that runs for each job.

## Sharing between accounts

An account has one slow job at a time (AI reading, a rebuild, a folder import),
held by a lock named after it (`account_lock` in the database module). Eight jobs
run side by side, so one account's long line of work leaves seven places for
others. With more than eight accounts busy at once, the next one waits. Saves
and privacy changes have a lock of their own for each account.

A worker that stopped part way leaves its job holding the lock. As it starts,
the worker queues such jobs again. This counts on there being one worker.
[test_sharing.py](../../tests/worker/test_sharing.py) covers HOST-11.

## Rules that must stay true

1. No business rules here. A job calls the module that owns the work.
2. A job must be safe to run twice.
3. A job is saved in the same transaction as the change that caused it.

## Decisions

- Procrastinate keeps the job queue in PostgreSQL, so there is no second server to run.
- "note saved" and "privacy changed" go to the
  [AI queue](../extraction/README.md). "note deleted" only writes a log line.
- "import folder" [reads an uploaded zip](../library/folder_import.md) into notes.
- "image removed" deletes a deleted picture's file, and is tried 10 times. In
  Docker the worker shares the `files` volume with the API.

## Tests

[tests/worker](../../tests/worker/test_app.py) starts it on a real database. SAVE-6 is in [tests/notes](../../tests/notes/test_jobs.py), EXTR-4 in
[tests/extraction](../../tests/extraction/test_queue.py).

## Where to look next

- [How the backend fits together](../../README.md)
- [The job queue's tables](../../migrations/README.md)
