# Importing a PDF

Turns one PDF into a note with its text, and keeps the file. The screen is the
[import tab](../../../web/src/screens/library/import/README.md).

## Public functions

`PdfImports` in [pdf_import_service.py](pdf_import_service.py).

| Method | Does |
| --- | --- |
| `add(owner, file_name, data, cloud_allowed=...)` | Makes the note and keeps the file |
| `of_note(owner, note_id)` | The files kept with a note |
| `read(owner, file_id)` | One file |

The endpoints are `POST /import/pdf?file_name=...&cloud_allowed=...`, with the
file as the body, `GET /notes/{note_id}/files` and `GET /files/{file_id}`.

## The files

- [pdf_text.py](pdf_text.py): reading the text with pypdf (BSD-3-Clause).
- [pdf_schemas.py](pdf_schemas.py): the limits and the refusals.
- [pdf_tables.py](pdf_tables.py): `attached_file`, made by migration
  [issue324](../../migrations/versions/issue324_keep_the_pdf_a_note_came_from.py).
- [pdf_repository.py](pdf_repository.py): its queries.

## Rules that must stay true

1. The note and the file are both kept, or neither is.
2. Without the box ticked, the note goes to no cloud model.
3. No account can open or list another's file.
4. The file goes only when its note or its account does.

## Decisions

- The request does the reading, with no job: one file takes seconds. The result
  takes the place of the last import's report. It is refused while a folder is
  being read.
- The note is named after the file. Each paragraph the PDF gives keeps its line
  breaks. Headings, tables and pictures are not rebuilt.
- A PDF with no text on any page is refused as scanned. Pages with none among
  pages with text are counted in the report.
- The same file again adds nothing. Once its note is deleted it can be
  imported again.
- A file can be up to 25 MB, 2,000 pages and 2 million characters of text.
  pypdf has no time limit, so a file made to be slow holds one request.
- Files are kept beside the [images](README.md), so a backup, the storage limit
  and deleting an account cover them. Both exports hold them in `files/`. The
  JSON export's format version stays 1: an older copy loads it without the PDFs.

## Tests

[test_pdf_import.py](../../tests/library/test_pdf_import.py) covers PDF-1 and
PDF-2, and [test_import_privacy.py](../../tests/journeys/test_import_privacy.py)
EXTR-6 and where a PDF's words go.
