# History screen

A note's earlier versions, at `/notes/<id>/history`: read one, see what
restoring it would change, and restore it. It follows the
[history design](../../../../docs/design/screens/history/history.html).

## The files

- [HistoryScreen.tsx](HistoryScreen.tsx): loading, failed, offline and missing.
- [Versions.tsx](Versions.tsx): the chosen version and "Restore this version".
- [VersionList.tsx](VersionList.tsx): the list, grouped by
  [sittings.ts](sittings.ts).
- [Preview.tsx](Preview.tsx): the text, with the changes from
  [compare.ts](../../shared/compare.ts). [HistoryPage.tsx](../../HistoryPage.tsx) hands this
  screen the [editor](../note/README.md)'s way of showing text.
- [useRestore.ts](useRestore.ts), [historyApi.ts](historyApi.ts): the calls.

## Rules that must stay true

1. Restoring adds a version. Nothing here changes or removes one.
2. A restore with no answer is sent again with the same ID.
3. A restore says which version was current on screen. If a newer one arrived,
   the writer is told, and it stays in the list.
4. Nothing is restored offline, or while this browser holds unsent writing for
   the note.

## Decisions

- Every save is a version, so the list shows one entry for each sitting (saves
  less than 10 minutes apart). The others open under it: none are left out.
- A version that the next one was not written from always has its own entry.
- Changes are shown by whole paragraph, list or table.
- Versions do not record the device, so the design's "Phone" and "This laptop"
  are not shown. "Before restoring" shows until you leave the screen.

## Tests

[HistoryScreen.test.tsx](HistoryScreen.test.tsx) covers loading, a single
version, errors and restoring, and [sittings.test.ts](sittings.test.ts) the
grouping and the comparison.
