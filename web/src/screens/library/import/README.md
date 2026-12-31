# Import tab

Brings in a zipped folder of Markdown, and reports what came of it. It follows
the [import design](../../../../../docs/design/screens/library/import.md). The
server's side is [importing a folder](../../../../../server/sonder/library/folder_import.md).

## The files

- [ImportTab.tsx](ImportTab.tsx): which step shows.
- [ChooseFile.tsx](ChooseFile.tsx): picking or dropping a zip, and the cloud box.
- [Progress.tsx](Progress.tsx): sending, then the count of files.
- [Report.tsx](Report.tsx): the counts, with [Problems.tsx](Problems.tsx), or
  that it stopped.
- [useImport.ts](useImport.ts) moves between the steps, and
  [importApi.ts](importApi.ts) calls the server.
- [Heading.tsx](Heading.tsx): each step's title, which takes the keyboard.

## Decisions

- The cloud box is unticked for every import and never stored.
- The last report is what the tab opens on, until another file is chosen.
- An upload is kept outside the screen, so coming back still shows it.
- PDF is not offered yet ([issue 324](https://github.com/AB-Law/Sonder/issues/324)).
  Missing links and pictures are not reported until the server counts them
  ([issue 320](https://github.com/AB-Law/Sonder/issues/320)).

## Tests

[ImportTab.test.tsx](ImportTab.test.tsx) covers each step, and
[import.spec.ts](../../../../e2e/import.spec.ts) IMP-6.
