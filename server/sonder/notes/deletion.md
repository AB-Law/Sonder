# Deleting a note

Part of the [notes module](README.md).

## The files

- [deletion.py](deletion.py): `lock_for_deletion`, then `delete_note` once other
  modules have removed what they made from the note, in the same transaction.
  `delete_note` queues `NoteDeleted`.
- [deletion_repository.py](deletion_repository.py): the queries, and finding
  another note that holds one of this note's pictures.
- [deletion_tables.py](deletion_tables.py): the `deleted_note` table, made by
  migration [issue74](../../migrations/versions/issue74_deleted_notes.py).

The [bin](../library/bin.md) deletes the same way, and keeps a copy to restore
from. [binning.py](binning.py) reads and writes back the note's own rows.

## Rules that must stay true

1. A deleted note leaves only its ID, and nothing but an import brings it back.
2. All of it is removed, or none of it.

## Decisions

- `deleted_note` holds no text. It stops a change sent late, such as one written
  with no connection, from making the note again.
- Deleting the same note twice succeeds both times.
- The IDs are not exported.

## Tests

[test_deletion.py](../../tests/library/test_deletion.py) covers HIST-2, late
changes, two accounts and copied pictures.
