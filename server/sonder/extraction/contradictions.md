# Contradictions between canon notes

Part of the [extraction module](README.md). The task `find_contradictions` holds
a canon note against the other canon notes of its space, and keeps what may not
both be true, with a quote from each. The
[graph module](../graph/contradictions.md) stores them.

## Public functions

| Method | Does |
| --- | --- |
| `FindContradictions.read(owner, note)` | The task the queue runs ([contradicting.py](contradicting.py)) |
| `ContradictionChecks.made_canon(owner, note_id)` | Queues it at once, from [contradiction_queue_service.py](contradiction_queue_service.py) |

## How it works

1. A note that is not canon, or has no canon note beside it, stops here.
2. Its paragraphs are turned into numbers, on your own computer.
3. The closest paragraphs of the other canon notes are picked.
4. The model is asked about each pair, one call for each.
5. One is kept only with a reason and two quotes that are really there.

## Rules that must stay true

1. Only canon notes of one space are compared, while its status labels are on.
2. If either paragraph is private, the local model compares them.
3. "No AI" text is never compared.

## Decisions

- At most 8 pairs each time, closest first, and only paragraphs of 4 words or
  more. There is no least similarity: two lines that clash can be worded very
  differently.
- The closest 500 paragraphs are looked at for each one, then the canon ones
  taken. In a very large library a canon pair could be missed.
- It runs after a save and when a note is made canon. Switching a space's labels
  on, or adding a canon note elsewhere, checks nothing until then.
- A pair the model was not asked about again keeps what was found before.
- Its calls count against the monthly limit.
- No real model has been tried on it, so how well it finds them is not known.

## Tests

[test_contradicting.py](../../tests/extraction/test_contradicting.py) covers
STOR-5, private paragraphs and two accounts. STOR-6 is a score:
[evals](../../evals/contradictions.py).
