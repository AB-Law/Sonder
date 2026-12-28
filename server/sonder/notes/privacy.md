# Who may read a note

Part of the [notes module](README.md). It is the one place that answers this.
The AI gateway asks here, and no feature decides for itself.

## Public functions

| Function | Does |
| --- | --- |
| `NotePrivacy.get(owner, note_id)` | The setting, its level, where the note lives and the paragraphs held back |
| `NotePrivacy.choose(owner, note_id, setting)` | Changes the setting |
| `NoteReferences.privacy(owner, note_ids)` | The level of each note |
| `NoteReferences.paragraph_privacy(owner, keys)` | The level of each paragraph |
| `readable_paragraphs(database, owner, keys)` | Each paragraph's words and level |

The settings are `default`, `local_only`, `cloud_allowed` and `no_ai`. The
levels are `cloud_allowed`, `local_only` and `no_ai`, from most open to most
private. The endpoints are `GET` and `PUT /notes/{note_id}/privacy`.

## The files

- [privacy_rules.py](privacy_rules.py): the rules, with no database.
- [privacy_levels.py](privacy_levels.py): the level of notes and paragraphs.
- [paragraph_reading.py](paragraph_reading.py): words and level from one moment,
  for the [AI gateway](../ai_gateway/README.md).
- [privacy_service.py](privacy_service.py): choosing, and `PrivacyChanged`.
- [privacy_repository.py](privacy_repository.py),
  [privacy_tables.py](privacy_tables.py) and
  [privacy_schemas.py](privacy_schemas.py): the `note_privacy` table, made by
  migration [issue143](../../migrations/versions/issue143_note_privacy.py).

## Rules that must stay true

1. Journal and Inbox notes are local only unless that one note is opted in.
2. A paragraph is at least as private as every note it links to.
3. A note or paragraph left out of an answer must not be read at all.
4. No account can read or change another's setting.

## Decisions

- There is no switch for the whole journal: each page is opted in by itself.
- Other notes are cloud allowed by default.
- A note with no row has the default, so a new note needs no setup.
- An @ link puts the other note's name into the paragraph. A name can hold a
  link too, so links are followed until there are no more.
- A link to a note that was deleted, or that names no note, is local only:
  how private its name is can no longer be told.
- `PrivacyChanged` is queued when the setting changes, and when sorting a
  thought out of the Inbox changes its level. It does not list the paragraphs
  elsewhere that link to the note: ask for their level when you use them.
- Only the newest text is judged. Writing copied by hand into another note, with
  no link, takes that note's level.
- The setting is in the JSON export. An export from before it loads as default.

## Tests

[test_privacy.py](../../tests/notes/test_privacy.py) covers PRIV-9, the
defaults, opting in, sorting and two accounts;
[test_privacy_rules.py](../../tests/notes/test_privacy_rules.py) the rules, and
[tests/api](../../tests/api/test_privacy.py) the endpoints.
