# Daily pages

One journal page per account for each calendar day. A page is an ordinary note,
so it is read and saved like any other.

## Public functions

`DailyPages` in [service.py](service.py) gives a `DailyPage`: the date and the note.

| Method | Does |
| --- | --- |
| `today(owner)` | The page of today's date in the saved time zone |
| `page(owner, day)` | The page of any date |

| `written_days(owner, first, last)` | The dates in that range whose page has words |
| `previews(owner, first, last)` | Those dates, each with how its words begin |

`today` and `page` create an empty page the first time. `NoteReferences.journal_notes(owner,
note_ids)` says which notes are journal pages.

## The files

- [daily_service.py](daily_service.py): getting or creating a page.
- [journal_day.py](journal_day.py): which date it is in a time zone.
- [daily_repository.py](daily_repository.py) and
  [daily_tables.py](daily_tables.py): the `daily_page` table, added by
  [issue57](../../migrations/versions/issue57_daily_pages.py).

## Rules that must stay true

1. An account has at most one page for a date.
2. A note listed in `daily_page` is journal text, so it is private.
3. No account can see another's pages.

## Decisions

- A page stores a date, not a moment, so changing time zone never moves it.
- It has no title: the date is its name.
- Being listed in `daily_page` is what marks a note private. There is no second
  flag that could disagree.
- `today` is refused while no time zone is saved, rather than guessing the day.
- Requests for the same page wait for each other, and the note and its date are
  saved together or not at all.

## Tests

[test_daily_pages.py](../../tests/notes/test_daily_pages.py) and
[test_journal_day.py](../../tests/notes/test_journal_day.py) cover JOUR-1 and
JOUR-2. The endpoints are in
[tests/api](../../tests/api/test_daily_pages.py).
