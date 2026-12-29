# Reading a note

Part of the [extraction module](README.md).

## Public functions

| Function | Does |
| --- | --- |
| `NoteReader(database, gateway).read(owner, note_id)` | The people, places, ideas and links in one note, as `Findings` |

Each item and link has a quote and the ID of its paragraph. `Findings` names the
version that was read. Reading stores nothing: [linking.py](linking.py) does.
It raises `NoteNotFoundError`, `NoteChangedError` or a `GatewayError`.

## The files

- [reader.py](reader.py): reads the note and asks the gateway.
- [answers.py](answers.py): the shape a model answers in. Its descriptions are
  the model's instructions.
- [quotes.py](quotes.py): what is kept, with no database.
- [findings.py](findings.py): what comes out.

## Rules that must stay true

1. A model can only answer with items, links and which ideas to keep.
2. A reading of an older version of a note is thrown away.

## Decisions

- If a reading suggests any idea, a second request reviews the ideas and drops
  the weak ones, with the links that used them. It can only drop. It is a call
  that is counted against the monthly limit.
- A quote must match one paragraph exactly, capitals and all.
- A link also needs a real quote, and both ends must be kept items.
- A broken or half answer is tried once more. The gateway records both tries,
  and the second failure is raised.
- A local model runs with no randomness, so its second try may fail the same way.
- A paragraph marked "no AI" is left out and the rest is read. One held back for
  a link keeps the whole note on your own computer, as the gateway rules.
- The whole note goes in one request. A very long one may not fit a local model.

## Tests

[test_quotes.py](../../tests/extraction/test_quotes.py) covers EXTR-1, and
[test_reader.py](../../tests/extraction/test_reader.py) EXTR-2, EXTR-6, privacy
and two accounts. EXTR-5 is scored by [AI scoring](../../evals/README.md).
