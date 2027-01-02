# Search

Keyword search, embeddings and search by meaning. It is in the knowledge layer.

## Public functions

Other modules use only [service.py](service.py).

| Method | Does |
| --- | --- |
| `by_words(owner, SearchQuery)` | The owner's notes that have the words, best first |

[Search by meaning](by-meaning.md) adds to these, and is what the
[endpoint](../api/search.py) calls.

[schemas.py](schemas.py) says what a query holds: the words, and optionally a note
type and the dates the note was last edited between. Each result has the note's
type name, if it has a type, and when it was last edited. The
[endpoint](../api/search.py) adds the names of the spaces each note is in, as
search and spaces share a layer. Notes of separate spaces are found too.

[Paragraphs for a question](questions.md) are what the assistant will answer
from.

`Meanings` keeps [what each paragraph means](meanings.md), for search by meaning.

The query of the text itself is in
[notes/text_search.py](../notes/text_search.py), because only the notes module
reads its tables.

## Rules that must stay true

1. A search returns only the owner's notes.
2. Embeddings are always made by a local model.

## Decisions

- PostgreSQL full text search with the `simple` configuration: words in any
  language, with no stemming. A word of three letters or more also finds the
  words that begin with it, so "walk" finds "walking". A quoted phrase and a
  left-out word are taken whole.
- The words can be anywhere in a note. A quoted phrase has to be in one
  paragraph. A note is listed once, with the paragraph that has most of the words.
- Notes with more of the words in one paragraph come first, then the better
  match, then the last edited.
- A note was last edited when its newest version was stored. No column holds it,
  so it is read once for each note that has the words.
- The database works out the search words when a paragraph is stored, so a save
  is searchable at once and older notes were filled in. No job does it.
- Words can be written as in a web search: `"a phrase"`, `-word` and `or`.
  `-word` leaves out a note that has the word anywhere. A search with only
  left-out words finds nothing.
- A journal page is listed as "Journal" and its day, in search, review and the
  graph, not by how it begins.
- Emoji are kept in the text but cannot be searched for.
- With 5,000 notes of 600 words, searches take under 200 ms. With 10,000, a word
  in most paragraphs takes about 400 ms.

## Tests

[test_search.py](../../tests/search/test_search.py) covers SRCH-1 and the search
half of SAVE-8, words across paragraphs, filters and a second account.
[test_query_terms.py](../../tests/notes/test_query_terms.py) covers how what is
typed is split.
[test_search_migration.py](../../tests/search/test_search_migration.py) covers
notes written before search. SRCH-2 comes with search by meaning.

## Where to look next

- [How the backend fits together](../../README.md)
- Privacy rules: [decision 0002](../../../docs/decisions/0002-privacy.md)
