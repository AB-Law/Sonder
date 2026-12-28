# Library

Imports, files and export. It is in the features layer.

## Public functions

Other modules use only [service.py](service.py): the `Images` class, and the
data and errors it takes and gives, defined in [schemas.py](schemas.py).

| Method | Does |
| --- | --- |
| `add(owner, note_id, image_id, data)` | Keeps an image for a note |
| `read(owner, image_id)` | The image and its kind |

Imports and export are not built yet.

## The files

- [image_kinds.py](image_kinds.py): which files are kept.
- [files.py](files.py): the image files on disk.
- [repository.py](repository.py): the database queries.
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

## Where to look next

- [How the backend fits together](../../README.md)
