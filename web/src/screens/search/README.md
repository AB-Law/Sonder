# Search screen

Finds notes by exact words, at `#search`. Ctrl K (Command K on a Mac) opens it
from any signed-in screen. It follows the
[search design](../../../../docs/design/screens/search/search.html).

## The files

- [SearchScreen.tsx](SearchScreen.tsx): the box and what is under it.
- [useSearch.ts](useSearch.ts): searches when typing pauses, or on Enter.
- [FilterBar.tsx](FilterBar.tsx) and [filters.ts](filters.ts): type and date.
- [Outcome.tsx](Outcome.tsx): start, loading, failed or results, and
  [counted.ts](counted.ts) says how many.
- [Results.tsx](Results.tsx): the list. A result opens its note at the paragraph.
- [highlight.ts](highlight.ts) and [Marked.tsx](Marked.tsx): marks the words.
- [remembered.ts](remembered.ts): keeps the search for Back.
- [searchApi.ts](searchApi.ts): the API call.

The shortcut and the address are in
[searchAddress.ts](../../shared/searchAddress.ts), and going to the paragraph is
[useFoundParagraph.ts](../note/useFoundParagraph.ts).

## Rules that must stay true

1. The words searched for never go in an address.

## Decisions

- The date filter is by when a note was created, which is what the API offers.
  The design says "Edited", and needs a backend change first.
- A result shows its date but not its type, which the API does not send.
- The API sends plain snippets, so the words are found again to mark them.
- At most 50 results. There are no further pages yet.

## Tests

[SearchScreen.test.tsx](SearchScreen.test.tsx) covers start, loading, empty and
error states, filters and opening a result,
[highlight.test.ts](highlight.test.ts) and [filters.test.ts](filters.test.ts)
their two parts, and [search.spec.ts](../../../e2e/search.spec.ts) the keyboard
path from the shortcut to the paragraph.
