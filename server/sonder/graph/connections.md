# Connections for the "Me" page

Part of the [graph module](README.md). Pairs of notes AI thinks belong together,
and what you said about each. [Extraction](../extraction/connecting.md) finds
them.

## Public functions

The `Connections` class, from [connection_service.py](connection_service.py).

| Method | Does |
| --- | --- |
| `listed(owner)` | Suggested and kept, newest first |
| `choose(owner, id, to)` | Keep or reject, or take either back |
| `leads(owner, note_id)` | Pairs with this note still worth asking about |
| `store_in(session, owner, note_id, found)` | Adds AI's answers |

The endpoints are in [api/features/connections.py](../api/features/connections.py).

## Rules that must stay true

1. A rejected connection does not come back.
2. What you kept or rejected survives reading everything again.
3. One is shown only while both quotes are there, both notes are in real life,
   and neither is "no AI". One not yet kept also goes once you link the two or
   say they are not related.
4. A reason is as private as the more private paragraph.

## Decisions

- One `connection` row for each pair, made by migration
  [issue196](../../migrations/versions/issue196_connections.py). It is in no
  [set of AI results](result_sets.md), so a switch of sets does not touch it.
  Unanswered ones from the old model stay while their words do.
- Marking a note "no AI" removes its rows. A rejected one stays, with no words.
- Deleting a note removes its rows.
- Every row is exported and restored.
- "Not related" on a note also stops the pair being suggested here. Rejecting
  here does not remove a related note.

## Tests

[test_connections.py](../../tests/extraction/test_connections.py) and the
[endpoints](../../tests/graph/test_connections_api.py).
