# Reading everything again

Part of the [extraction module](README.md). After choosing a better model, every
note is read into a [second set of results](../graph/result_sets.md). You
compare the two, then keep one. Your notes are never changed.

## Public functions

From [rebuild_service.py](rebuild_service.py). Each takes the owner.

| Function | Does |
| --- | --- |
| `RebuildEstimates.options(owner)` | Cost and time of each choice, rough |
| `Rebuilds.start(owner, choice)` | Starts reading with the local or cloud model |
| `Rebuilds.status(owner)` | Reading, paused, stopped or ready, and how far |
| `Rebuilds.go_on(owner)` | Tries again after a stop or a pause |
| `Rebuilds.compare(owner)` | What accepting would change. Changes nothing |
| `Rebuilds.accept(owner)` | Uses the new results, with your decisions |
| `Rebuilds.discard(owner)` | Keeps the current results |
| `Rebuilds.resume()` | Queues unfinished rebuilds as the worker starts |
| `RebuildSteps.run(key)` | One background job: reads one note |

The endpoints are under `/ai/rebuild`: [api/rebuild.py](../api/rebuild.py).

## The files

- [rebuild_steps.py](rebuild_steps.py): the job, and what stops it.
- [rebuild_reading.py](rebuild_reading.py): reading one note into the new set.
- [rebuild_progress.py](rebuild_progress.py), [rebuild_tables.py](rebuild_tables.py):
  which notes are read. Made by migration
  [issue166](../../migrations/versions/issue166_rebuild_progress.py).
- [rebuild_estimate.py](rebuild_estimate.py): the cost and time shown first.
- [rebuild_schemas.py](rebuild_schemas.py): what goes in and out.

## Rules that must stay true

1. The current results are not changed until you accept.
2. A cloud choice never goes over the monthly limit, and never reads with the
   local model what was meant for the cloud: it pauses.
3. A local choice calls no company.
4. Privacy is checked at each call, as for any reading.

## Decisions

- One note for each job, stored with its progress in one transaction, so a
  restart goes on where it was.
- A note saved after it was read is read again. One saved after everything is
  ready is read the usual way once you accept.
- A note the model fails on three times in a row is passed over, counted as
  failed, and read the usual way once you accept.
- With the model off or the limit reached it waits, and tries again by itself
  (after 5 minutes, or an hour).
- The cost shown assumes four calls a note. The time assumes 25 seconds a note.
  Neither is measured. The limit is checked at each call whatever they say.
- Rebuild progress is not exported, as the new set is not.

## Tests

[test_rebuild.py](../../tests/extraction/test_rebuild.py) covers REVW-3, REVW-4,
going on after a crash, the limit and two accounts.
