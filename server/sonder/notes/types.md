# Note types and fields

Part of the [notes module](README.md). A type is a kind of note, such as a book.

## Public functions

`NoteTypes` in [service.py](service.py).

| `NoteTypes` method | Does |
| --- | --- |
| `all(owner)` | Every type with its fields |
| `create(owner, NewNoteType)` | Stores a type and its fields |
| `rename(owner, type_id, name)` | Renames a type. The name must be free |
| `delete(owner, type_id, also)` | Deletes a type and its fields |
| `add_field(owner, type_id, FieldDefinition)` | Adds a field to a type |
| `properties(owner, note_id)` | A note's type and field values |
| `set_type(owner, note_id, type_id)` | Gives a note a type, or none |
| `set_values(owner, note_id, ValueChanges)` | Fills in or empties fields |

A field is text, a number, a date (`2026-01-31`) or a choice from a list.

Deleting a type keeps its notes and their words. They become plain notes, and
what they held in its fields is deleted. `also` runs in the same transaction:
the spaces module uses it to take the type's block off each overview. Fields
cannot be renamed or deleted yet.

## The files

`type_*.py` are the service, data, queries and tables.
[field_values.py](field_values.py) says which values each kind of field accepts.

## Tests

[test_note_types.py](../../tests/notes/test_note_types.py) and
[test_field_values.py](../../tests/notes/test_field_values.py).
