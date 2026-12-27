# Labels and type

Part of the [writing screen](README.md).

## The files

- [NoteLabels.tsx](NoteLabels.tsx): topics and #labels above the title, with
  [useNoteGroups.ts](useNoteGroups.ts).
- [NoteDetails.tsx](NoteDetails.tsx): the Details panel.
  [DetailsBody.tsx](DetailsBody.tsx) picks the type and
  [FieldInput.tsx](FieldInput.tsx) fills a field, with
  [useNoteDetails.ts](useNoteDetails.ts) and [detailsApi.ts](detailsApi.ts).
- [useStored.ts](useStored.ts): whether the server has the note yet.

## Decisions

- A topic is a collection and a #label is a tag. A topic has its own remove
  button, which the design lacks, or there would be no way to take one off.
- Both appear once the note is stored, as the API needs its ID.
- A text, number or date field is saved on leaving it or on Enter.

## Tests

[NoteLabels.test.tsx](NoteLabels.test.tsx) and
[NoteDetails.test.tsx](NoteDetails.test.tsx) cover loading, empty and error
states, and [library.spec.ts](../../../e2e/library.spec.ts) covers both end to
end.
