# Search screen

Finds notes by words and by meaning. Ctrl K (Command K on a Mac), or "Search"
in the menu, opens a box over the screen you are on. All results, with filters,
are on a screen at `#search`. It follows the
[search design](../../../../docs/design/screens/search/search.html) and
the [search by meaning design](../../../../docs/design/screens/ai/meaning.html).

## The files

- [SearchBox.tsx](SearchBox.tsx): the box over a screen.
- [SearchScreen.tsx](SearchScreen.tsx): the box and what is under it.
- [useSearch.ts](useSearch.ts): searches when typing pauses, or on Enter.
- [FilterBar.tsx](FilterBar.tsx) and [filters.ts](filters.ts): type and date.
- [Outcome.tsx](Outcome.tsx): start, loading, failed or results, and
  [counted.ts](counted.ts) says how many.
- [Results.tsx](Results.tsx): the two groups, and
  [ResultRow.tsx](ResultRow.tsx) one result, which opens its note at the
  paragraph.
- [highlight.ts](highlight.ts) and [Marked.tsx](Marked.tsx): marks the words.
- [remembered.ts](remembered.ts): keeps the search for Back.
- [searchApi.ts](searchApi.ts): the API call.

The shortcut and the address are in
[searchAddress.ts](../../shared/searchAddress.ts), and going to the paragraph is
[useFoundParagraph.ts](../note/useFoundParagraph.ts).

## Rules that must stay true

1. The words searched for never go in an address.

## Decisions

- The box shows the first six results and has no filters. It fills a phone's
  screen.
- What is typed in the box is forgotten when it closes, unless it is taken to
  the search screen.
- The date filter, and the date a result shows, are of the note's last edit.
- A result names the note's spaces, then its type, then the date. One with
  neither shows the date alone.
- The API sends plain snippets, so the words are found again to mark them.
- At most 50 results. There are no further pages yet.
- Matches with the words are listed first, under "Has your words". Matches by
  meaning follow under "Close in meaning" with the AI mark, shown as quotes
  with nothing marked.
- When the model is off, missing or too slow, the screen says these are word
  matches only.

## Tests

[SearchBox.test.tsx](SearchBox.test.tsx) covers the box,
[SearchScreen.test.tsx](SearchScreen.test.tsx) covers start, loading, empty and
error states, both labels, meaning search being off, filters and opening a
result,
[highlight.test.ts](highlight.test.ts) and [filters.test.ts](filters.test.ts)
their two parts, and [search.spec.ts](../../../e2e/search.spec.ts) the keyboard
path from the shortcut to the paragraph.
