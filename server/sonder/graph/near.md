# Notes near a note

The data for one note's graph (GR-1): accepted links into and out of it, up to
two steps. `GET /notes/{note_id}/near` in [api/features/near.py](../api/features/near.py).
No AI is called, and nothing is stored.

`POST /notes/{note_id}/near/find` answers where a name is, when it is not on
the page drawn. It is a POST so that the words stay out of access logs.

## Public functions

`NearNotes.of_note(owner, note_id, after=0, filters=None)` in
[near_service.py](near_service.py) gives:

- `notes`: ID, name, type, tags and steps. The middle note is first, then best
  first. Never more than 500.
- `links`: every accepted link between those notes, with its kind, who made it,
  its paragraph ID and that paragraph's words.
- `total`: how many notes are within two steps.
- `next`: send it as `after` for the next ones, or null.

`NearNotes.find(owner, note_id, name, filters=None)` gives the best note with
those letters in its name and the `after` that draws it, or None.

## Search and filters, for every graph view

[filters.py](filters.py) has `GraphFilter` (a type, a tag, yours or AI's
links). The space and everything views take the same one, and narrow with it
before choosing their 500: `links_by` first, then `wanted_notes`.

## Rules that must stay true

1. A note in another world than the middle one is shown, but the walk never goes
   on from it, and a link between two such notes is not shown.
2. Rejected links, deleted notes and another account's notes are not there.
3. Best first: fewer steps, then reached by your link before only by AI's, then
   the most linked, then by ID, so the order is the same every time.

## Decisions

- With a link filter, only those links are followed, counted and drawn.
- A type or tag filter shows only the notes that match, and always the middle
  one. A match two steps away is still shown when the note leading to it does
  not match: it then has no line, and is in the list.
- A journal page or Inbox thought is that and not its type, as on screen.
- "The most linked" counts all of a note's accepted links, not only the drawn
  ones.
- A next page replaces the drawing, so it starts again with the middle note.
- A note two steps away brings the note that leads to it onto its page, even if
  that one was on an earlier page. So every dot is joined to the middle, and a
  page can list a note twice across pages.
- A paragraph ID with no words means the paragraph was removed. No paragraph ID
  means the link was never in the text.
- The walk loads every accepted link's ends and every note's world, and works
  in Python. IDs stay text until the page is chosen, which is several times
  faster than UUIDs at 30,000 links.

## The files

- [near_walk.py](near_walk.py): the order and the pages, with no database.
- [near_repository.py](near_repository.py): its queries.
- [notes/card_service.py](../notes/card_service.py): name, type and tags.

## Tests

[test_near.py](../../tests/graph/test_near.py) covers GRPH-1, GRPH-3, a second
account, a deleted note and a rejected link.
[test_near_walk.py](../../tests/graph/test_near_walk.py) covers order and pages.
[test_near_speed.py](../../tests/graph/test_near_speed.py) times a note with
3,000 links.
