# Two sets of AI results

Part of the [graph module](README.md). When AI reads everything again, the new
results go into a second set, so that the two can be compared before one is
kept. The app shows only the current set.

## Public functions

The `ResultSets` class and `working_in`, from
[result_set_service.py](result_set_service.py), and `Comparisons`. Each method takes the owner.

| Function | Does |
| --- | --- |
| `ResultSets.start(owner)` | Makes a new set, or returns the one there |
| `ResultSets.new_set(owner)` | The new set being filled, if there is one |
| `ResultSets.discard(owner, set_id)` | Throws the new set away |
| `ResultSets.make_current(owner, set_id)` | Replaces the current set with it |
| `Comparisons.of(owner, set_id)` | What that would change |
| `working_in(set_id)` | Graph reads and writes inside are of that set |

## What is in a set

Found items, mentions, AI's links (related notes too) and AI's questions with
your answers. The `set_id` column is empty for the current set.

Links you made, your rejections and the places of boxes on a map are in no set.

## Rules that must stay true

1. Outside `working_in`, nothing of a new set is read, changed or exported.
2. A new set is seen with your own links, so AI does not repeat them.
3. An item, its mentions and what is merged into it are in one set. The database
   refuses otherwise.
4. Deleting a note removes what both sets hold of it.
5. A link of a new set does not stop a note moving to another world.

## Decisions

- Queries are narrowed in one place, [result_sets.py](result_sets.py), not in
  each query. A new table of AI results only has to use `InResultSet`.
- An SQL string or a trigger is not narrowed. It must look at `set_id` itself.
- `make_current` replays your decisions on the new set in its own transaction
  ([replay.py](replay.py)), so none made while it was filled is lost. Writes
  wait while it does.
- Rejections are applied again. Answered questions and the links a yes made come
  back as they were.
- An item you merged or answered about stays the item it was, under the same ID.
  It takes what the new set found under its name in its notes, and keeps what
  the new set missed while the words are still there.
- `Comparisons.of` ([comparison_service.py](comparison_service.py)) makes the
  switch and rolls it back, so it shows exactly what accepting would give.
- Links that came to join two worlds, or repeat one of yours, are dropped by the
  switch.
- A new set is not exported. It is made by migration
  [issue165](../../migrations/versions/issue165_two_sets_of_ai_results.py).

## Tests

[test_result_sets.py](../../tests/graph/test_result_sets.py).
