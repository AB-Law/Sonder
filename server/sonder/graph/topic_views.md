# Views on one topic, by date

Part of the [graph module](README.md). Everything you [said](stated_views.md)
about one topic, oldest first. The topic is one of your notes.

## Public functions

`TopicViews.of_note(owner, note_id)`, from
[topic_view_service.py](topic_view_service.py). The routes are in
[api/features/topic_views.py](../api/features/topic_views.py):

| Route | Does |
| --- | --- |
| `GET /notes/{note_id}/views` | The views on that note's topic |
| `POST /views/{view_id}/rejection` | "Not my view" |
| `DELETE /views/{view_id}/rejection` | Undo |

## Rules that must stay true

1. A view is shown only while its words are still in their paragraph.
2. Words from a "no AI" paragraph, or from a separate world, are not shown.
3. No view is ranked, marked as an error or said to replace another.

## Decisions

- A view is on a note's topic when AI tied it to that note, or when its topic has
  the note's name or a name [merged](merging.md) with it. A view tied to another
  note is left to that note.
- So two people who share a name share these views.
- The date is the journal page's day. Otherwise it is the day of the first saved
  version that has the words, in your time zone.
- A note in a separate world shows no views, whatever its name.
- The same words stored under two names of a topic are listed once, and "not my
  view" hides both.

## Tests

[test_topic_views.py](../../tests/graph/test_topic_views.py).
