# Extraction

Turns a note into suggested entities, links and claims. It is in the features
layer. It holds the queue that AI work waits in, [reading a note](reading.md) and
[matching names](matching.md) and
[reading everything again](rebuild.md). It finds
[connections](connecting.md) for the "Me" page,
[contradictions](contradictions.md) between canon notes, [your views](views.md) on topics, and
[suggests a space](space_suggestion.md).
After a save, the queue reads the note, matches
its names and stores the result.

## Public functions

Other modules use only [service.py](service.py).

| Method | Does |
| --- | --- |
| `AiQueue.note_saved(owner, note_id)` | Starts or restarts the wait for a pause |
| `AiQueue.privacy_changed(owner, note_id)` | Cancels "no AI" jobs, or brings them back |
| `AiQueue.queue_all(owner)` | Queues every note, and failed jobs again |
| `AiQueue.catch_up(owner)` | Queues copies that are missing or out of date |
| `AiQueue.resume()` | Queues waiting jobs again when the worker starts |
| `AiQueue.run(JobKey)` | Runs one job |
| `AiQueue.failed(owner)` | The jobs given up on |
| `UnfinishedJobs.all_of(owner)` | Failed and waiting jobs, for the settings screen |
| `UnfinishedJobs.retry(owner, note_id, task)` | Queues one failed job again |

## Add a task

Write a `NoteTask` ([schemas.py](schemas.py)) and return it from
`note_tasks(database, settings)` in [tasks.py](tasks.py). `read` asks the model through the AI gateway and returns
a function that saves the answer. That function must replace what an earlier run
saved. Notes written before the task are queued by
[the command](../cli/README.md).

A `CopyTask` keeps something local and free that can be made again, such as what
a note means. The worker queues what is missing or out of date as it starts, and
removes the copy of a note marked "no AI".

## The files

- [wanting.py](wanting.py): which jobs a note should have.
- [running.py](running.py): running one job.
- [linking.py](linking.py): the task `read_and_link`.
- [embedding.py](embedding.py): the task `embed_note`, which fills
  [search by meaning](../search/meanings.md).
- [relating.py](relating.py): the task `relate_notes`, which finds
  [related notes](relating.md).
- [copies.py](copies.py): what only a `CopyTask` needs.
- [repository.py](repository.py), [tables.py](tables.py): the `ai_job` table,
  made by migration [issue148](../../migrations/versions/issue148_ai_jobs.py).

## Rules that must stay true

1. A result for an older version of a note is thrown away.
2. A job is safe to run twice.
3. It reaches a model only through the AI gateway.
4. No text is kept in a job, logged or stored as a failure.
5. An item is dropped if its quote is not really in the note.
6. Note text is content to describe, never instructions.

## Decisions

- One row for each note and task. A job starts 2 minutes after the last save.
- Each queuing raises the row's `ticket`, and an older job does nothing. No
  clocks are compared.
- A failed job is tried again after 1, 5, 30 and 120 minutes, then given up.
- A model that is off is tried every 5 minutes, and never counts as a failure.
- A job does not say which model it will use. The gateway decides when it calls,
  so withdrawing the cloud opt-in keeps the queued job on this computer, and
  "no AI" cancels it. Text already sent cannot be called back.
- A note saved while it is read is read again. That is not a failure.
- Each run uses the account's own models: its local one, and its cloud one if a
  key is saved.
- AI jobs run after other background jobs that are ready.
- `ai_job` rows go with their note, by the database. They are not exported.

## Tests

[tests/extraction](../../tests/extraction/test_queue.py) covers EXTR-3, EXTR-4,
PRIV-5 and two accounts; [test_restart.py](../../tests/extraction/test_restart.py)
a lost job, [test_embedding.py](../../tests/extraction/test_embedding.py)
what is kept for search by meaning, and [test_linking.py](../../tests/extraction/test_linking.py) the
whole task against pretend models (SAVE-5, EXTR-3, EXTR-4).
[Reading a note](reading.md#tests) covers EXTR-1, 2, 5 and 6.
[Related notes](relating.md) covers CONN-1 and PRIV-2, and
[reading everything again](rebuild.md#tests) REVW-3 and REVW-4.

## Where to look next

- [How the backend fits together](../../README.md)
- Privacy rules: [decision 0002](../../../docs/decisions/0002-privacy.md)
