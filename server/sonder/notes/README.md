# Notes

Objects, versions, passages and privacy settings.

## Public functions

Nothing yet. The tables exist, and the functions that use them come next. Other
modules will use only its `service.py`.

## Tables

[tables.py](tables.py) describes them. Migration
[0002](../../migrations/versions/0002_note_tables.py) creates them.

| Table | Holds |
| --- | --- |
| `object` | One thing you write, and the world it belongs to |
| `object_version` | Every saved text, and the version it was edited from |
| `passage` | Each paragraph as it reads now, with an ID that never changes |

## Rules that must stay true

1. The text you wrote is the permanent record.
2. Nothing is overwritten silently. Conflicting edits are both kept.

## Decisions

- Each save adds a version with the whole document, so no wording is lost.
- The device chooses the IDs of notes, versions and paragraphs, so a change sent
  twice cannot be stored twice.
- A paragraph ID is unique within its note, not across notes, so copied text
  does not stop a save.
- A removed paragraph keeps its row with an empty position, so that anything
  pointing at it still can.
- The database refuses a version or paragraph that points into another note.
- Everything is in the main world, `MAIN_WORLD_ID`, until spaces exist.

## Tests

[tests/notes](../../tests/notes/test_tables.py) covers the tables. Its planned test cases are SAVE-1 to SAVE-8, JOUR-1, JOUR-2, INBX-1 and HIST-1.

## Where to look next

- [How the backend fits together](../../README.md)
- Privacy rules: [decision 0002](../../../docs/decisions/0002-privacy.md)
