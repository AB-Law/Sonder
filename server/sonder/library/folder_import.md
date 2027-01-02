# Importing a folder

Turns a zipped folder of Markdown into notes. The screen for it is the
[import tab](../../../web/src/screens/library/import/README.md).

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
- [zip_gate.py](zip_gate.py): refuses a zip whose list of files is too big to
  hold in memory, before it is read.
- [folder_note.py](folder_note.py): the dates, day, name and privacy of a file.
- [folder_tally.py](folder_tally.py): one file taken in and counted, with its
  pictures.
- [folder_plan.py](folder_plan.py): which note each file becomes, read first so
  that links can name it.
- [folder_refs.py](folder_refs.py): what an address in a file leads to.
- [folder_connect.py](folder_connect.py): the last step, giving new notes their
  links, and with [folder_properties.py](folder_properties.py) their tags,
  collections, type and fields.
- [folder_labels.py](folder_labels.py): which of a file's fields can be used.
- [obsidian_syntax.py](obsidian_syntax.py): `[[wiki links]]` and `#tags`.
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
- A standard Markdown link to another `.md` file becomes a link between the
  notes. It is read from the file's folder, or else from the top of the zip.
- `[[Wiki links]]`, as Obsidian writes them, become links too. The name may
  leave out folders, `.md` and capitals: the file nearest the top of the zip is
  meant. One that names no file stays as written and is reported.
  `![[picture.png]]` shows the picture.
- A `#tag` among the words is given to the note, and stays in the words. Code
  and addresses hold none, and `#12` is not one.
- A file with an ID is a Sonder export, so neither sign means anything in it.
- Words of a link that only name the note give way to it. Other words stay,
  with the link after them in brackets.
- A picture in the zip is kept once, however many notes show it.
- `tags`, `collections`, `type` and the values under `fields` are given to the
  note. A tag or type you have is used again. A new field is a number or a date
  only if every value of it in the zip is one, and text otherwise. Fields of
  your own, such as `mood:`, stay as words.
- The links an export lists come back with their kind, but not those AI found:
  they are not yours to have made. Spaces do not come back. The
  [JSON export](export.md) keeps both.
- What a note lacks is reported, and the first 200 are listed. The note's name
  is read when the report is asked for, so the report holds none.
- Only files this run adds are connected. A file imported before is not read
  again, so adding a missing file later does not mend a link to it.

## Tests

[test_folder_import.py](../../tests/library/test_folder_import.py) covers PORT-3
and PORT-4, [test_folder_connections.py](../../tests/library/test_folder_connections.py)
IMP-4 and IMP-5, and
[test_import_privacy.py](../../tests/journeys/test_import_privacy.py) IMP-3.
