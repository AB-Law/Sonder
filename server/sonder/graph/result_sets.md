# Two sets of AI results

Part of the [graph module](README.md). When AI reads everything again, the new
results go into a second set, so that the two can be compared before one is
kept. The app shows only the current set.

## Public functions

The `ResultSets` class and `working_in`, from
[result_set_service.py](result_set_service.py). Each method takes the owner.

| Function | Does |
| --- | --- |
| `ResultSets.start(owner)` | Makes a new set, or returns the one there |
| `ResultSets.new_set(owner)` | The new set being filled, if there is one |
| `ResultSets.discard(owner, set_id)` | Throws the new set away |
| `ResultSets.make_current(owner, set_id)` | Replaces the current set with it |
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
- `make_current` drops your answers and merges with the old set. Whoever fills a
  new set (issue 166) puts your decisions into it first.
- A rejection made while a new set waits does not remove anything from that set.
  Issue 166 also handles this before the switch.
- Links that came to join two worlds, or repeat one of yours, are dropped by the
  switch.
- A new set is not exported. It is made by migration
  [issue165](../../migrations/versions/issue165_two_sets_of_ai_results.py).

## Tests

[test_result_sets.py](../../tests/graph/test_result_sets.py).
