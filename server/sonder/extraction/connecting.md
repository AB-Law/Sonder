# Connections for the "Me" page

Part of the [extraction module](README.md). After a save, the task
`find_connections` looks for notes you never linked that may belong together,
and keeps each with a reason and a quote from both. The
[graph module](../graph/connections.md) stores them.

## Public functions

| Method | Does |
| --- | --- |
| `FindConnections.read(owner, note)` | The task the queue runs |
| `ConnectionFinder.compare(owner, lead)` | Asks about one pair, storing nothing |
| `ConnectionStates.of(owner)` | Whether any note is waiting or failed, from [connection_state_service.py](connection_state_service.py) |

## How it works

1. Pairs come from what was already found: [related notes](relating.md), and
   notes that mention the same person, place or idea. No note is read again.
2. At most 3 pairs are picked for each save: other kinds of note first, then
   those edited furthest apart.
3. The model is asked about each pair, one call for each.

## Rules that must stay true

1. If either paragraph is private, the local model compares them.
2. "No AI" text and notes in a separate world are never compared.
3. A reason is kept only with two quotes that are really there.
4. The model is told to say what the passages share, never how you feel or what
   you are like.

## Decisions

- Pairs only, not groups. The API returns a list of notes, so groups can come.
- A "no" is kept, so the same two paragraphs are not asked about again.
- Pairs only the local model may read go first. If it is off, they are passed
  over; if that leaves nothing, the job waits.
- Calls are counted against the monthly limit like any other.
- Reading everything again does not run this task. It goes by the current set.
- Notes written before this are queued by [the command](../cli/README.md).
- No real chat model has been tried on it yet.

## Tests

[test_connections.py](../../tests/extraction/test_connections.py) covers SELF-1 to
SELF-4 and two accounts. `python -m evals.connections` scores SELF-1 and SELF-5
with [your own model](../../evals/README.md).
