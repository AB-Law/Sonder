# Importing a folder

Turns a zipped folder of Markdown into notes. The screen for it is not built yet.

## Public functions

`FolderImports` in [folder_import_service.py](folder_import_service.py).

| Method | Does |
| --- | --- |
| `start(owner, file_name, data, cloud_allowed=...)` | Keeps the zip and queues the work |
| `last(owner)` | The last import: how far it is, then what came of it |
| `run(owner, run_id)` | Reads the zip. The worker calls it |
| `resume(owner)` | Queues a half done import again, when the worker starts |

The endpoints are `POST /import/folder?file_name=...&cloud_allowed=...`, with
the zip as the body, and `GET /import/folder`.

## The files

- [folder_zip.py](folder_zip.py): reading the zip.
- [folder_note.py](folder_note.py): the dates, day, name and privacy of a file.
- [folder_tally.py](folder_tally.py): one file taken in and counted.
- [folder_import_tables.py](folder_import_tables.py): `import_run` and
  `imported_file`, made by migration
  [issue319](../../migrations/versions/issue319_import_a_folder.py).
- [notes/incoming_service.py](../notes/incoming_service.py): storing the note.

The words are read as [reading Markdown](markdown_reading.md) says.

## Rules that must stay true

1. A second import of the same folder adds nothing.
2. Your own writing is never written over.
3. One bad file does not stop the others, and it is named.
4. Without the box ticked, no imported note goes to a cloud model. Journal and
   Inbox text stays on this computer even with it ticked.
5. No account can see or change another's import.

## Decisions

- A file came in already if its path did, or if a file of the same name and
  words did under another folder. So a re-zipped folder adds nothing. A file
  that was both moved and changed comes in as a new note.
- A file that changed since it came in is reported, and your note stays.
- A note you deleted is not brought back.
- A file named as a date, such as `2024-03-04.md`, is that day's journal page. If
  the page has words, the file is reported and not imported. An empty page is
  filled.
- Files in a folder called `journal`, `daily`, `daily notes` or `inbox` are
  private, dated or not.
- Dates come from the fields at the top of the file, or else from the zip, read
  in your time zone.
- A note is named by its first line, so a file that does not start with a
  heading gets its file name as one. A Sonder export is left as it is.
- Hidden files and folders, such as `.trash`, are left out.
- A zip can be 500 MB, unpack to 2 GB and hold 20,000 files. One Markdown file
  can be 2 MB. The zip is read, never unpacked, and is deleted afterwards.
- `imported_file` keeps fingerprints of paths and words, never the words. It is
  not in the JSON export. A database backup holds it.
- Pictures, links between files, tags, collections, types and fields do not
  come yet ([issue 320](https://github.com/AB-Law/Sonder/issues/320)). A file
  imported before then is not read again for them.

## Tests

[test_folder_import.py](../../tests/library/test_folder_import.py) covers PORT-3
and PORT-4, and [test_import_privacy.py](../../tests/journeys/test_import_privacy.py)
IMP-3.
