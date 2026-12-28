# Library

Imports, files and export. It is in the features layer.

## Public functions

Other modules use only [service.py](service.py): the `Images` and `Exports`
classes, and their data and errors, defined in [schemas.py](schemas.py) and
[export_schemas.py](export_schemas.py).

| Method | Does |
| --- | --- |
| `add(owner, note_id, image_id, data)` | Keeps an image for a note |
| `read(owner, image_id)` | The image and its kind |
| `Exports.write(owner, format, target)` | [Everything, as a zip](export.md) |

Imports are not built yet.

## The files

- [image_kinds.py](image_kinds.py): which files are kept.
- [files.py](files.py): the image files on disk.
- [repository.py](repository.py): the database queries.
- [export_service.py](export_service.py), [markdown_folder.py](markdown_folder.py),
  [markdown.py](markdown.py) and [file_names.py](file_names.py): the export.
- [tables.py](tables.py): the `image` table, made by migration
  [issue51](../../migrations/versions/issue51_images_in_notes.py).

## Rules that must stay true

1. An export keeps everything needed to import it again.
2. Importing the same folder twice creates no duplicates.
3. No account can read or add to another's images.
4. A kept image is never changed or deleted, so old versions of a note keep it.

## Decisions

- Images are files in `SONDER_FILES_DIR`, not rows, so the database stays small.
  A backup needs that folder as well as the database. In Docker it is the
  `files` volume. [backup](../../../backup/README.md) copies both.
- PNG, JPEG, GIF and WebP up to 10 MB, told apart by their first bytes. SVG is
  refused because it can carry scripts.
- An image belongs to the note it was added to. Its description is part of the
  note's text, so it is saved and restored with it.
- The device chooses the image's ID, so an upload sent twice is kept once.

## Tests

[tests/library](../../tests/library/test_images.py) covers adding and reading,
two accounts and which files are refused. The planned test cases PORT-1 to
PORT-4 are still to come. BACK-1 is in [backup](../../../backup/README.md).
two accounts and which files are refused.
[test_export.py](../../tests/library/test_export.py) covers both exports and
SAVE-8, and [test_markdown.py](../../tests/library/test_markdown.py) the text
and file names. PORT-2 is checked by hand. PORT-1, PORT-3, PORT-4 and BACK-1
are still to come.

## Where to look next

- [How the backend fits together](../../README.md)
