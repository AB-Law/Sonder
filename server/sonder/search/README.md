# Search

Keyword search, embeddings and search by meaning. It is in the knowledge layer.

## Public functions

Other modules use only [service.py](service.py).

| Method | Does |
| --- | --- |
| `by_words(owner, SearchQuery)` | The owner's notes that have the words, best first |

[schemas.py](schemas.py) says what a query holds: the words, and optionally a note
type and the dates the note was created between.

The query of the text itself is in
[notes/text_search.py](../notes/text_search.py), because only the notes module
reads its tables.

## Rules that must stay true

1. A search returns only the owner's notes.
2. Embeddings are always made by a local model.

## Decisions

- PostgreSQL full text search with the `simple` configuration: whole words in any
  language, with no stemming. "walk" does not find "walking".
- The words must all be in one paragraph, and a note is listed once.
- The database works out the search words when a paragraph is stored, so a save
  is searchable at once and older notes were filled in. No job does it.
- Words can be written as in a web search: `"a phrase"`, `-word` and `or`.
- Emoji are kept in the text but cannot be searched for.
- With 10,000 notes of 600 words, a word in most paragraphs takes about 300 ms.
  Rarer words take under 200 ms.

## Tests

[test_search.py](../../tests/search/test_search.py) covers SRCH-1 and the search
half of SAVE-8, filters and a second account.
[test_search_migration.py](../../tests/search/test_search_migration.py) covers
notes written before search. Export does not exist yet, and SRCH-2 comes with
search by meaning.

## Where to look next

- [How the backend fits together](../../README.md)
- Privacy rules: [decision 0002](../../../docs/decisions/0002-privacy.md)
