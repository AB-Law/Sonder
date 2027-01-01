# Library

Lists every note, narrowed by space, type and label, and makes types and
their fields. It
follows the [Library design](../../../../docs/design/screens/library/library.html)
and [types design](../../../../docs/design/screens/library/types.html).

## The files

- [LibraryScreen.tsx](LibraryScreen.tsx): the Me, Notes, Types and Import tabs.
- [import/](import/README.md): the Import tab.
- [me/](me/README.md): the Me tab.
- [NotesTab.tsx](NotesTab.tsx): what to narrow by, in
  [Filters.tsx](Filters.tsx), and the list.
- [NoteListing.tsx](NoteListing.tsx): the pages of notes, drawn by
  [NoteRows.tsx](NoteRows.tsx), with [NoMatches.tsx](NoMatches.tsx) for none.
  [useBrowse.ts](useBrowse.ts) reads them, and
  [editedWhen.ts](../../shared/editedWhen.ts) puts a time into words.
- [TypesTab.tsx](TypesTab.tsx): the types, each a
  [TypeSection.tsx](TypeSection.tsx), with [typesApi.ts](typesApi.ts).
- [FormDialog.tsx](../../shared/FormDialog.tsx): the pop-up form, used by
  [NameDialog.tsx](NameDialog.tsx) and [FieldDialog.tsx](FieldDialog.tsx).
- [Waiting.tsx](Waiting.tsx): loading and failed.

## Decisions

- On a wide screen the filters are a column beside the notes. Labels stay in a
  list that opens, because there can be very many. The other tabs keep to one
  narrow column.
- The list is read 50 notes at a time, with "Show more notes" for the next ones.
  The keyboard moves to the first of them.
- The filters narrow each other. Journal pages are not listed, even when tagged.
- Each note names its spaces. Collections are not offered here: one is the same
  thing as a note’s topic, and is shown only after that topic is opened.
- What is chosen is in the address, so Back from a note returns to the same
  filters and order. It returns to the first page only.
- The Bin tab ([bin](bin/BinTab.tsx)) lists deleted notes, with Restore and
  Delete for good.
- A type can be renamed or deleted. Deleting one keeps its notes as plain
  notes, and the screen says that what its fields held goes.
- Fields, tags and topics cannot be renamed here, as in the design.

## Tests

[LibraryScreen.test.tsx](LibraryScreen.test.tsx) covers loading, empty and error
states, and [library.spec.ts](../../../e2e/library.spec.ts) tags a book with
fields and finds it by its topic and among all notes.
