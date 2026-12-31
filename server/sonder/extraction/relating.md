# Related notes

Part of the [extraction module](README.md). After a save, the task `relate_notes`
looks for other notes that are about the same thing, and keeps each
one with a reason and a quote from both sides. The
[graph module](../graph/related.md) stores them.

## Public functions

| Method | Does |
| --- | --- |
| `RelateNotes.read(owner, note)` | The task the queue runs |
| `NoteRelater.find(owner, note, known)` | The same, storing nothing |
| `RelatedStates.of_note(owner, note_id)` | Where this task is with a note, from [related_state_service.py](related_state_service.py) |

## How it works

1. The note's paragraphs are turned into numbers, on your own computer.
2. The closest paragraphs of other notes are picked, from the numbers kept for
   [search by meaning](../search/meanings.md). No model is asked.
3. The model is asked about each pair, one call for each.
4. A link is kept only with a reason and two quotes that are really there.

## Rules that must stay true

1. If either paragraph is private, the local model compares them.
2. "No AI" text is never compared.
3. Both notes are in one world.
4. A pair you said is not related is not asked about again.

## Decisions

- At most 8 notes are compared each time, and only paragraphs of 5 words or more.
- The closest come first, whatever kind of note they are. Putting notes of
  another kind first left most related pairs of made-up notes uncompared: 21 of
  50 were, against 35 of 50 now.
- A paragraph counts from a similarity of 0.45, the line search by meaning uses.
- Notes already linked, either way, are not compared.
- A link stays while both its quotes do, and the model is not asked again.
- A "no" is not kept, so a pair may be asked about after a later save.
- Pairs only the local model may read go first. If it is off, the job waits
  before any cloud call is paid for.
- Notes written before this are queued by [the command](../cli/README.md).
- No real chat model has been tried on it yet.

## Tests

[test_relating.py](../../tests/extraction/test_relating.py) covers CONN-1,
PRIV-2, rejected pairs and two accounts. `make eval MODEL=local` scores CONN-1
on the [sample notes](../../evals/README.md).
