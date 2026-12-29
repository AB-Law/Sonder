# Suggesting a space

Part of [extraction](README.md). `SpaceSuggestions.for_note(owner, note_id)`
in [space_suggestion_service.py](space_suggestion_service.py) names the space a
note probably belongs to, or none, which means "not sure".

`dismiss(owner, note_id, space_id)` says no: that space is not suggested for
that note again. It is kept in `dismissed_space_suggestion`
([suggestion_tables.py](suggestion_tables.py)), goes with its note or space, and
is not exported.

## Rules that must stay true

1. It never moves a note.
2. It calls no model and sends nothing anywhere. It compares the numbers already
   kept for [search by meaning](../search/meanings.md), which only the local
   model makes, so private notes stay on this computer.
3. A paragraph that was removed or is now "no AI" is not compared.
4. Only the owner's notes and spaces are read.

## Decisions

- Worked out each time it is asked for, so it is never old.
- After a dismissal the next best space is not offered in its place.
- None for a journal page, a note already in a space, or a note with no numbers
  yet. Numbers are made a little while after writing stops.
- A space needs 2 readable notes. It is judged by the 3 closest of its newest 50.
- "Not sure" when the best space is not close enough, or not clearly ahead of the
  next. Both limits are in [space_fit.py](space_fit.py).
- The limits are guesses until scored with the real model.

## Tests

[test_space_fit.py](../../tests/extraction/test_space_fit.py) covers the rule and
[test_space_suggestion.py](../../tests/extraction/test_space_suggestion.py) the
endpoint, private notes and two accounts. STOR-4 is scored on made-up scenes,
with your local model:

```sh
cd server && uv run python -m evals.space_suggestion
```
