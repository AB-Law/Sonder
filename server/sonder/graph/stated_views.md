# Views you state about topics

Part of the [graph module](README.md). What you said you think about a topic, in
your own words. [Extraction](../extraction/views.md) finds them.

## Public functions

The `StatedViews` class, from [stated_view_service.py](stated_view_service.py).

| Method | Does |
| --- | --- |
| `topics_in(owner, note_id)` | What AI found that the note mentions |
| `of_note(owner, note_id)` | The views found in one note |
| `store_in(session, owner, note_id, found)` | Replaces what a reading found |
| `reject(owner, id)`, `take_back(owner, id)` | "Not my view", and undo |

## Rules that must stay true

1. A rejected view does not come back.
2. Views belong to one account, and to the note that holds the words.
3. Marking a note "no AI" removes its words. Deleting it removes its rows.

## Decisions

- A topic is a found person, place or idea, or a note AI linked a name to.
- One `stated_view` row for each view, made by migration
  [issue273](../../migrations/versions/issue273_keep_the_views_you_state_about_topics.py).
  It is in no [set of AI results](result_sets.md), and names its topic, so it
  outlasts the items a rebuild makes again.
- A rejection covers the same topic in the same paragraph, or with overlapping
  words in the same note, since an edit or a new model quotes a little
  differently.
- Views are not checked against the note here. Whoever lists them must check the
  words are still there and may be shown.
- Every row is exported and restored.
- Nothing lists them by topic or rejects one through the web API yet.

## Tests

[test_viewing.py](../../tests/extraction/test_viewing.py).
