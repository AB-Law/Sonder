# Your views on topics

Part of the [extraction module](README.md). After a note is read, the task
`find_views` looks for what you say you think about a topic AI found in it, and
keeps each view with your exact words. The
[graph module](../graph/stated_views.md) stores them.

## Public functions

| Method | Does |
| --- | --- |
| `FindViews.read(owner, note)` | The task the queue runs ([viewing.py](viewing.py)) |
| `ViewSwitch.is_on(owner)`, `turn(owner, on=)` | "Find my views", from [view_switch_service.py](view_switch_service.py) |

## Rules that must stay true

1. A note that mentions no found topic causes no model call.
2. A view needs words that are really in the note, and a topic already found.
3. A note in a separate world is never looked through: that view is a
   character's, not yours.
4. Private paragraphs are read on your computer only, as the gateway rules.
5. With the switch off, no call is made. Views already found stay.

## Decisions

- One call for each note, with the paragraphs AI may read. No topic name is
  sent: the model names the topic, and [view_quotes.py](view_quotes.py) matches
  it to one found, or to one the quote names.
- It waits while the note has not been read, as there may be no topics yet.
- Notes saved while the switch is off are looked through when saved again.
- Reading everything again does not run it. Its views are kept by topic name.
- Its cost is shown apart on AI settings and counts against the monthly limit.
- No real model has been tried on it, so how well it finds views is not known.

## Tests

[test_viewing.py](../../tests/extraction/test_viewing.py) covers CLAM-2, 3, 4, 9
and 10 and two accounts, and
[test_view_quotes.py](../../tests/extraction/test_view_quotes.py) CLAM-5.
