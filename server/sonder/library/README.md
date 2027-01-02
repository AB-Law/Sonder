# Library

Imports, files and export. It is in the features layer.

## Public functions

Other modules use only [service.py](service.py): the `Images` and `Exports`
and `Imports` classes, and their data and errors, defined in [schemas.py](schemas.py),
[export_schemas.py](export_schemas.py) and [import_schemas.py](import_schemas.py).

| Method | Does |
| --- | --- |
| `add(owner, note_id, image_id, data)` | Keeps an image for a note |
| `read(owner, image_id)` | The image and its kind |
| `NoteDeletion.delete(owner, note_id)` | Deletes a note and all made from it |
| `Exports.write(owner, format, target)` | [Everything, as a zip](export.md) |
| `Imports.load(owner, zip)` | [Loads a JSON export](export.md#load-it-again) into an empty Sonder |

`AccountDeletion.delete(owner, password, address)` in
[account_deletion_service.py](account_deletion_service.py) deletes an account.
Its rows go at once, and a job then removes its pictures and waiting zips.

A zipped folder of Markdown is imported by
[`FolderImports`](folder_import.md). One PDF is imported by
[`PdfImports`](pdf_import.md).

## The files

- [image_kinds.py](image_kinds.py): which files are kept.
- [storage_service.py](storage_service.py): the hosted
  [storage limit](storage.md).
- [files.py](files.py): the image files on disk.
- [repository.py](repository.py): the database queries.
- [deletion.py](deletion.py): deleting a note, in one transaction. It is here
  because it needs `notes`, `graph`, `spaces` and the images.
- `bin_*.py`: the [bin](bin.md), which restores a deleted note.
- [export_service.py](export_service.py), [markdown_folder.py](markdown_folder.py),
  [markdown.py](markdown.py) and [file_names.py](file_names.py): the export.
- [import_service.py](import_service.py) and [import_file.py](import_file.py):
  the import.
- `folder_*.py`: the [import of a folder](folder_import.md).
- [tables.py](tables.py): the `image` table, made by migration
  [issue51](../../migrations/versions/issue51_images_in_notes.py).

## Rules that must stay true

1. An export keeps everything needed to import it again.
2. Importing the same folder twice creates no duplicates.
3. No account can read or add to another's images.
4. A kept image is never changed, and is deleted only with its note or its
   account, so old versions of a note keep it.
5. After an account is deleted, no row or file of it remains, apart from the
   job queue's record of jobs that were running, which holds only IDs.

## Decisions

- Images are files in `SONDER_FILES_DIR`, not rows, so the database stays small.
  A backup needs that folder as well as the database. In Docker it is the
  `files` volume. [backup](../../../backup/README.md) copies both.
- PNG, JPEG, GIF and WebP up to 10 MB, told apart by their first bytes. SVG is
  refused because it can carry scripts.
- An image belongs to the note it was added to. Its description is part of the
  note's text, so it is saved and restored with it.
- A picture that another note also holds moves to that note instead of being
  deleted. Files are removed by a job that is tried again if it fails.
- The device chooses the image's ID, so an upload sent twice is kept once.

## Tests

[tests/library](../../tests/library/test_images.py) covers adding and reading,
two accounts and which files are refused. BACK-1 is in [backup](../../../backup/README.md).
[test_deletion.py](../../tests/library/test_deletion.py) covers HIST-2.
[test_export.py](../../tests/library/test_export.py) covers both exports and
SAVE-8, and [test_markdown.py](../../tests/library/test_markdown.py) the text
and file names. PORT-2 is checked by hand.
[test_import.py](../../tests/library/test_import.py) covers PORT-1 and PORT-5 to
PORT-11, and [test_folder_import.py](../../tests/library/test_folder_import.py)
PORT-3 and PORT-4. BACK-1 is still to come.

## Where to look next

- [How the backend fits together](../../README.md)
