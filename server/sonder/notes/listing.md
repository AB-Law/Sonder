# The list of notes

Part of [notes](README.md). The Library's list: every note with its name, a line
of preview, its type, its labels and when it was last edited.

## Public functions

`NoteList(database).page(owner, ListQuery)` in [service.py](service.py) answers a
`NotePage`. [list_schemas.py](list_schemas.py) holds both. The endpoint is
`GET /notes`, and `POST /notes/find-by-name` for the @ picker, which takes the
words in the body so they are not logged: [api/note_list.py](../api/note_list.py).

`NoteChoices(database).by_name(owner, name, limit, from_note)`, in
[link_choices.py](link_choices.py), answers that endpoint.

## Rules that must stay true

1. The list holds only the owner's notes.
2. Journal pages and unsorted [Inbox](inbox.md) thoughts are never listed.

## Decisions

- At most 100 notes come at a time. `next` marks where a page ended, by the
  values the note was ordered by, so a note saved between two pages does not
  make the list start again. A note that moves while you page can be missed or
  seen twice, until the list is read again.
- The name is the first paragraph with words, and the preview is the next one.
- "Recently edited" is the time of the newest version.
- Title order ignores capitals. Notes with no words come last.
- `ListQuery.name` keeps the notes whose name holds those letters, ignoring
  capitals.
- The @ picker finds only notes of the open note's [world](worlds.py). From a
  separate space, real life notes come apart in `real_life`, once a name is
  typed, and `world_id` is that space's ID.
- Filters narrow each other: a note has to satisfy all of them.
- There is no stored title or edit time, so both are worked out for every note
  of the owner before a page is cut. This needs no migration. Store them on
  `object` if the list becomes slow.

## Tests

[test_listing.py](../../tests/notes/test_listing.py) covers the orders, pages,
filters, journal pages, the Inbox and two accounts. The endpoint is in
[tests/api](../../tests/api/test_note_list.py).
