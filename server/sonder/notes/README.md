# Notes

Objects, versions, passages, note types and privacy settings.

## Public functions

Other modules use only [service.py](service.py): the `Notes`, `NoteTypes` and
`NoteReferences` classes, and the data and errors they take and give, defined in
[schemas.py](schemas.py) and [type_schemas.py](type_schemas.py).

| Method | Does |
| --- | --- |
| `create(owner, NewNote)` | Stores a note and its first version |
| `save(owner, Change)` | Adds a version, and returns the other text if they conflict |
| `latest(owner, note_id)` | The newest version and its paragraphs |
| `version(owner, note_id, version_id)` | Any saved version |
| `history(owner, note_id)`, `restore(owner, Restore)` | Lists versions; brings one back |

`current_note()` and `every_note_id()` (with `current_versions()`) serve the
[AI queue](../extraction/README.md).

[Note types and their fields](types.md) are `NoteTypes`, `NoteGroups` holds [tags and collections](groups.md), `DailyPages` [journal pages](daily_pages.md),
`Inbox` [captured thoughts](inbox.md), `NoteList` [all notes](listing.md) and
`Conflicts` [choosing between two versions](conflicts.md), `NotePrivacy` [who may read a note](privacy.md). [Deletion](deletion.md) is apart.
[Search](../search/README.md) uses `NoteTextSearch.matches`. `NoteReferences` gives other
modules `names`, `paragraph_texts`, `edit_times`, `journal_notes` and
`inbox_notes` for note IDs. A note's name is its first paragraph with words, cut
at 200 characters. `FirstSaved` gives the day words were first saved in a note. Export reads with `read_notes_archive`, import uses `restore_notes_archive`.
The [folder import](../library/folder_import.md) stores a file as a note with
[`receive_note`](incoming_service.py), which writes over nothing you have written,
and asks `linked_from` which notes the text links to.
[Spaces](../spaces/README.md) uses `lock_note`, `ensure_note_types`,
`NoteTypes.all` and `NoteList.summaries` (type and first lines of chosen notes).
`owner` is the signed-in `AccountId`. A refusal raises `NoteError`, changes nothing.
Each new version queues `NOTE_SAVED_JOB` with `NoteSaved` for the [worker](../worker/README.md).

## The files

- [paragraphs.py](paragraphs.py) finds paragraphs in a document.
  [repository.py](repository.py) holds the database queries for text, and [text_service.py](text_service.py) the `Notes` class.
- [references.py](references.py): names and paragraphs, for other modules.
- [text_search.py](text_search.py): finding notes by words; [last_edit.py](last_edit.py).
  `type_*.py` and `group_*.py` are the same parts for types and groups.
- [field_values.py](field_values.py): which values each kind of field accepts.
- [versions.py](versions.py) stores a version. `archive_*.py` reads for export,
  and [restore_service.py](restore_service.py) puts one back.

## Tables

[tables.py](tables.py) describes them. Migration
[0002](../../migrations/versions/0002_note_tables.py) creates them, and
[0004](../../migrations/versions/0004_note_owners.py) adds the owner.
[0005](../../migrations/versions/0005_note_types.py) adds the types, [issue71](../../migrations/versions/issue71_keyword_search.py) indexes words and
[issue62](../../migrations/versions/issue62_tags_and_collections.py) adds groups.

| Table | Holds |
| --- | --- |
| `object` | One thing you write, its owner and its world |
| `object_version` | Every saved text, and the version it was edited from |
| `passage` | Each paragraph as it reads now, with an ID that never changes |
| `note_type` | A kind of note, such as a book, and its owner |
| `field_definition` | The fields of a type |
| `field_value` | What one note holds in one field |
| `conflict_choice` | Versions already chosen about ([more](conflicts.md)) |
| `note_privacy` | Who may read a note ([more](privacy.md)) |

## Rules that must stay true

1. The text you wrote is the permanent record.
2. Nothing is overwritten silently. Conflicting edits are both kept.
3. A version and its job are saved together, or neither is.
4. No account can read or change another's notes, types or field values.
5. Changing a note's type changes none of its text.

## Decisions

- A note has no title field: its name is read from its text, links included.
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
- A stale save, or restore, is stored as the newest version. The text it did not
  see stays as an earlier one and is returned as `unseen`. Nothing is merged.
- A change sent twice queues no second job.
- The job carries IDs only, so no writing is copied into the job queue.
- Saves of one note wait in turn. A reused version ID with new text is refused.
- Paragraphs are read from the document itself, so the two cannot disagree. Each
  paragraph, heading and code block needs a UUID in `attrs.id`.
- A null or half a two-part character anywhere in a document is refused.
- Values of an earlier type stay stored, and show again if the note returns to
  it. A value is replaced or removed only when that field is set.
- The database refuses a note whose type belongs to another account.
- No types are built in. Book and Person are types the owner creates. A space
  template creates its own when a space is made.
- Types and fields cannot yet be renamed or deleted.
- A change of type or values adds no version and queues no job.
- A refused value is never repeated in the reply or the error.
- A note is in `MAIN_WORLD_ID` unless in a [separate space](../spaces/separate_worlds.md).

## Tests

[tests/notes](../../tests/notes/test_service.py) covers creating, saving and
reading (SAVE-3), jobs (SAVE-6), history (HIST-1), owners, types, field values,
the paragraph rule and the tables. Endpoints: [tests/api](../../tests/api).

## Where to look next

- [How the backend fits together](../../README.md)
- Privacy rules: [decision 0002](../../../docs/decisions/0002-privacy.md)
