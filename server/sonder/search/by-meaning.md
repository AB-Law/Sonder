# Search by meaning

Part of [search](README.md). "wanting power" finds a note about ambition.

`MeaningSearch(database, models).search(owner, SearchQuery)` in
[meaning_service.py](meaning_service.py) returns the matches, each marked
`words` or `meaning`, and what became of the meaning search:

| `meaning` | Says |
| --- | --- |
| `used` | Notes close in meaning were looked for |
| `unavailable` | The local model is off, missing or too slow: words only |
| `not_used` | A `"quoted phrase"`, a `-word` or no word at all: words only |

The words typed are turned into numbers by the
[local model](../ai_gateway/embeddings.md), and compared with the
[numbers kept for each paragraph](meanings.md) by [nearest.py](nearest.py).

## Rules that must stay true

1. A search returns only the owner's notes.
2. The words searched for go to a company only if its
   [search model](../ai_gateway/cloud-search.md) was picked.
3. A paragraph now marked "no AI" is not found by meaning, even if numbers were
   kept for it. Privacy is asked at each search.
4. Notes with the words come first, in the same order as without this.

## Decisions

- A note is added by its closest paragraph, if that has a cosine similarity of at
  least 0.45. On the sample notes with `bge-m3`, related text mostly scored
  above this and random letters below 0.35.
- At most 10 notes are added by meaning, within the query's limit.
- A search waits at most 10 seconds for the model ([query_numbers.py](query_numbers.py)).
- There is no index: every paragraph is compared, which is fast enough for one
  person's notes.

## Tests

[test_meaning.py](../../tests/search/test_meaning.py) uses a pretend model.
How good the real model is (SRCH-2) is scored by `make eval MODEL=search`, see
[AI scoring](../../evals/README.md).
