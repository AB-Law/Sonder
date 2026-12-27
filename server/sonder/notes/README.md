# Notes

Objects, versions, passages and privacy settings.

## Public functions

Other modules use only [service.py](service.py): the `Notes` class, and the
types and errors it takes and gives, defined in [schemas.py](schemas.py).

| Method | Does |
| --- | --- |
| `create(owner, NewNote)` | Stores a note and its first version |
| `save(owner, Change)` | Adds a version, and returns the other text if they conflict |
| `latest(owner, note_id)` | The newest version and its paragraphs |
| `version(owner, note_id, version_id)` | Any saved version |

`owner` is the `AccountId` of the person signed in.

A refused request raises a `NoteError` and changes nothing.

Each new version also queues the job named `NOTE_SAVED_JOB`, carrying
`NoteSaved` (the owner, note and version IDs), for the [worker](../worker/README.md).

## The files

- [paragraphs.py](paragraphs.py): the rule for finding paragraphs in a document.
- [repository.py](repository.py): the database queries.

## Tables

[tables.py](tables.py) describes them. Migration
[0002](../../migrations/versions/0002_note_tables.py) creates them, and
[0004](../../migrations/versions/0004_note_owners.py) adds the owner.

| Table | Holds |
| --- | --- |
| `object` | One thing you write, its owner and its world |
| `object_version` | Every saved text, and the version it was edited from |
| `passage` | Each paragraph as it reads now, with an ID that never changes |

## Rules that must stay true

1. The text you wrote is the permanent record.
2. Nothing is overwritten silently. Conflicting edits are both kept.
3. A version and its job are saved together, or neither is.
4. No account can read or change another's notes.

## Decisions

- The owner is stored once, on `object`. Versions and passages are reached
  through it, so they cannot disagree about whose they are.
- Another account's note ID is refused as not found, or as already used when
  creating. Its version IDs are refused as already used. No text is returned.
- Each save adds a version with the whole document, so no wording is lost.
- The device chooses the IDs of notes, versions and paragraphs, so a change sent
  twice cannot be stored twice.
- A paragraph ID is unique within its note, not across notes, so copied text
  does not stop a save.
- A removed paragraph keeps its row with an empty position, so that anything
  pointing at it still can.
- The database refuses a version or paragraph that points into another note.
- A stale save is stored as the newest version. The text it did not see stays
  as an earlier version and is returned as `unseen`. Nothing is merged.
- A change sent twice queues no second job.
- The job carries IDs only, so no writing is copied into the job queue.
- Saves of one note wait for each other, so version numbers cannot clash.
- A version ID sent again with a different text is refused, not ignored.
- Paragraphs are read from the document itself, so the two cannot disagree. Each
  paragraph, heading and code block needs a UUID in `attrs.id`.
- Everything is in the main world, `MAIN_WORLD_ID`, until spaces exist.

## Tests

[tests/notes](../../tests/notes/test_service.py) covers creating, saving and
reading, including SAVE-3. [test_jobs.py](../../tests/notes/test_jobs.py) covers
the queued job, including SAVE-6. Beside them are tests of the paragraph rule and
the tables. [test_owners.py](../../tests/notes/test_owners.py) covers two accounts.
Test cases still to come are JOUR-1, JOUR-2, INBX-1, HIST-1 and the
rest of SAVE-1 to SAVE-8.

## Where to look next

- [How the backend fits together](../../README.md)
- Privacy rules: [decision 0002](../../../docs/decisions/0002-privacy.md)
