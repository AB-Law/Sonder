# Library

Browses notes by collection and label, and makes types and their fields. It
follows the [Library design](../../../../docs/design/screens/library/library.html)
and [types design](../../../../docs/design/screens/library/types.html).

## The files

- [LibraryScreen.tsx](LibraryScreen.tsx): the Notes and Types tabs.
- [NotesTab.tsx](NotesTab.tsx): choosing a collection and label, with
  [ChosenNotes.tsx](ChosenNotes.tsx) and [useBrowse.ts](useBrowse.ts).
- [TypesTab.tsx](TypesTab.tsx): the types, each a
  [TypeSection.tsx](TypeSection.tsx), with [typesApi.ts](typesApi.ts).
- [FormDialog.tsx](FormDialog.tsx): the pop-up form, used by
  [NameDialog.tsx](NameDialog.tsx) and [FieldDialog.tsx](FieldDialog.tsx).
- [Waiting.tsx](Waiting.tsx): loading and failed.

## Decisions

- Nothing is listed until a collection or label is chosen. The API cannot yet
  list every note, so "All notes", the type filter, ordering and the line of
  preview text from the design are still to come.
- With both chosen, the list holds the notes that are in both.
- The choice is in the address, so Back from a note returns to the same list.
- Types, fields, tags and collections cannot be renamed here, as in the design.

## Tests

[LibraryScreen.test.tsx](LibraryScreen.test.tsx) covers loading, empty and error
states, and [library.spec.ts](../../../e2e/library.spec.ts) tags a book with
fields and finds it in a collection.
