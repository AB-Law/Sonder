# Import tab

Brings in a zipped folder of Markdown or one PDF, and reports what came of it. It follows
the [import design](../../../../../docs/design/screens/library/import.md). The
server's side is [importing a folder](../../../../../server/sonder/library/folder_import.md) and
[importing a PDF](../../../../../server/sonder/library/pdf_import.md).

## The files

- [ImportTab.tsx](ImportTab.tsx): which step shows.
- [ChooseFile.tsx](ChooseFile.tsx): picking or dropping a file, and the cloud box.
- [Progress.tsx](Progress.tsx): sending, then the count of files.
- [Report.tsx](Report.tsx): the counts, with [Problems.tsx](Problems.tsx), or
  that it stopped. [Missing.tsx](Missing.tsx) lists the notes that lack a
  link, picture or field. [PdfResult.tsx](PdfResult.tsx) shows what a PDF
  became, and [NothingImported.tsx](NothingImported.tsx) why one could not be.
- [useImport.ts](useImport.ts) moves between the steps, and
  [importApi.ts](importApi.ts) calls the server.
- [Heading.tsx](Heading.tsx): each step's title, which takes the keyboard.

## Decisions

- The cloud box is unticked for every import and never stored.
- The last report is what the tab opens on, until another file is chosen.
- An upload is kept outside the screen, so coming back still shows it.
- A PDF that could not be read is not stored, so that message is gone once the
  tab is left. The last report stays as it was.
- The file is also listed under "Files" in the note's Details.

## Tests

[ImportTab.test.tsx](ImportTab.test.tsx) covers each step, and
[import.spec.ts](../../../../e2e/import.spec.ts) IMP-6 and a PDF.
