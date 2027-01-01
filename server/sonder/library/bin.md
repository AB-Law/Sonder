# The bin

Part of the [library module](README.md). A deleted note or thought waits 30 days
and can be put back. The screen is the
[bin tab](../../../web/src/screens/library/bin/BinTab.tsx).

## Public functions

`Bin` in [bin_service.py](bin_service.py).

| Method | Does |
| --- | --- |
| `all(owner)` | What is in the bin, newest first |
| `put(owner, note_id)` | Deletes a note so that it can be restored |
| `restore(owner, note_id)` | Writes it back |
| `destroy(owner, note_id)` | Deletes it for good |

The endpoints are `POST /notes/{id}/bin`, `GET /bin`, `POST /bin/{id}/restore`
and `DELETE /bin/{id}`. `DELETE /notes/{id}` still deletes for good, whether the
note is in the bin or not.

## The files

- [bin_tables.py](bin_tables.py): `binned_note`, made by migration
  [issue377](../../migrations/versions/issue377_note_bin.py).
- [deletion.py](deletion.py): removing a note's rows, which the bin also uses.
- `binning.py` in [notes](../notes/binning.py), [graph](../graph/binning.py) and
  [spaces](../spaces/binning.py): what each keeps and puts back.

## Rules that must stay true

1. A note in the bin is not in the app: its rows are gone, so no list, link,
   search or model can read it.
2. No account can see, restore or empty another's bin.
3. A restored journal page or thought is still private.

## Decisions

- A copy is kept and the note removed, rather than a "deleted" mark that every
  query would have to remember.
- Kept: the text and its versions, type and field values, tags, collections,
  places in spaces, the links you made, pictures and PDFs, journal day, Inbox
  and privacy.
- Not kept: what AI found, which it reads again; map positions; and the note
  named by a timeline event.
- A tag, type, field or space that is gone by then is left off.
- A journal page whose day has another page by now comes back as an ordinary
  note, set to stay on this computer.
- A link from a note that is itself in the bin, or gone, is not restored.
- Notes older than 30 days are removed the next time the bin is read or added
  to.
- The bin is not in exports. A database backup holds it, and deleting the
  account removes it.

## Tests

[test_bin.py](../../tests/library/test_bin.py).
