# Long text and all languages

A 50,000-word story can be pasted whole, and every character is kept.

## Decisions

- [pastedIds.ts](pastedIds.ts) gives pasted paragraphs their IDs before they go
  in. Left to the ID extension they are added one change at a time, and the
  editor takes time with the square of their number: 5,000 short paragraphs
  froze for several seconds.
- Two things are not characters and the database refuses them: the null, and half
  of a surrogate pair. [storable.ts](../../shared/storable.ts) drops them before
  a save or a captured thought is sent. Sent as they are, the save failed every
  time and nothing written after it reached the server.

## Tests

[pastedIds.test.ts](pastedIds.test.ts) and
[storable.test.ts](../../shared/storable.test.ts) cover the two files.
[long-text.spec.ts](../../../e2e/long-text.spec.ts) covers SAVE-7, and
[test_languages.py](../../../../server/tests/api/test_languages.py) SAVE-8.
