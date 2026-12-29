# Merging and splitting

Part of the [graph module](README.md). It keeps the matches AI was not sure of,
and joins or parts [found items](found.md). Every step can be taken back.

## Public functions

All from [service.py](service.py). Each takes the owner.

| Function | Does |
| --- | --- |
| `Questions.open(owner, note_id)` | What is still to be answered, for a note or all |
| `Answers.approve` | A note: links the sentence to it. An item: merges the two |
| `Answers.reject` | No. AI does not ask it again |
| `Answers.take_back` | Asks again, and undoes what a yes did |
| `Merging.merge(owner, keep, other)` | Two items become one, under `keep`'s name |
| `Merging.split_apart(owner, item)` | Undoes the merge that took this item in |
| `Merging.split(owner, item, notes)` | Those notes now mean someone else |

The note screen asks about notes, through [api/questions.py](../api/questions.py).
Questions about two items, and merging by hand, are on the
[review queue](review.md).

## The files

- [merging.py](merging.py), [answering.py](answering.py) and
  [questions.py](questions.py): the three classes above.
- [families.py](families.py): which items count as one.
- [reason_service.py](reason_service.py): why AI asks, and when that is shown.
- [suggestion_storing.py](suggestion_storing.py): keeping what AI was unsure of.
- [suggestion_tables.py](suggestion_tables.py) and
  [suggestion_schemas.py](suggestion_schemas.py): the table and the data, made by
  migration [issue163](../../migrations/versions/issue163_keep_doubtful_matches_and_merges.py).

## Rules that must stay true

1. Nothing is merged without your say.
2. A merge moves no mention, so splitting puts every one back.
3. Two worlds are never merged, nor offered for it. The database refuses it.
4. AI makes no note.
5. Your merges and answers outlast reading a note again.

## Decisions

- A merge is `entity.merged_into`. What was merged keeps its own row and name,
  so reading "Ada" again finds Ada, who still counts as Ada Okafor.
- Questions add up: a later reading does not ask about what a note already
  holds, so it must not close the question. It goes when its name leaves the
  note, and is hidden while its sentence is changed.
- A yes to a note makes a link marked as AI's, so "Remove link" is offered, and
  reading the note again keeps it.
- The model's sentence saying why is kept with the paragraphs it was sent and a
  digest of each. It is shown only while they all read the same and are of the
  note's world, and deleted with any of their notes. It is never logged.
- Splitting by hand is remembered as "not the same", so it is not asked again.
- When notes move to another world, a merge whose two sides part is undone, and
  stays undone if they come back.

## Tests

[test_merging.py](../../tests/graph/test_merging.py) covers REVW-2, STOR-2, a
second account, moves between worlds and deletion.
[found.spec.ts](../../../web/e2e/found.spec.ts) answers a question by keyboard.
