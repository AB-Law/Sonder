# Schedule

What you plan to do on a day. It shows beside the
[daily page](../notes/daily_pages.md), and is turned off until you turn it on.

## Public functions

Other modules use only [service.py](service.py): the `Schedules` class, the data
in [schemas.py](schemas.py), and for export and import
[archive_service.py](archive_service.py).

| Method | Does |
| --- | --- |
| `between(owner, first, last)` | Whether it is on, and the entries of those days |
| `show(owner, shown)` | Turns it on or off. The entries stay |
| `put(owner, id, details)` | Adds or changes an entry |
| `remove(owner, id)` | Deletes an entry |

## The files

- [tables.py](tables.py): the `schedule_entry` table, added by
  [issue364](../../migrations/versions/issue364_schedule.py).
- [repository.py](repository.py): its queries.

## Rules that must stay true

1. No account can read or change another's entries.
2. No AI reads an entry. It is as private as the journal.
3. An entry has both times or neither, and ends after it starts.

## Decisions

- A day and times of day, not moments, so a change of time zone moves nothing.
- The device chooses the ID, so a change sent twice is stored once.
- An entry stays within one day. Nothing repeats and nothing reminds.
- Importing another calendar is not built. It can add its own columns.

## Tests

[tests/schedule](../../tests/schedule/test_schedule.py).
