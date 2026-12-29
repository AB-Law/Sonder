# Timeline

The events of a space, earliest first. `Timeline` in
[service.py](service.py) has `events`, `save` and `remove`.

## The files

- [timeline_service.py](timeline_service.py): the rules for a change.
- [timeline_order.py](timeline_order.py): the order, and finding circles.
- [timeline_schemas.py](timeline_schemas.py): the data and refusals.
- [timeline_repository.py](timeline_repository.py): the queries.
- The `timeline_event` table is in [tables.py](tables.py), made by migration
  [issue178](../../migrations/versions/issue178_timeline.py).
- Endpoints: [api/timeline.py](../api/timeline.py).

## Rules that must stay true

1. An event has a date, or sits before or after another one. Never both, and no
   date is made up.
2. No events are placed in a circle. Changes wait for each other, so two made at
   once cannot close one. An export holding a circle is refused.
3. An event others are placed by cannot be removed.
4. A note taken out of the space, or deleted, leaves its event behind.

## Decisions

- A date is a year, a month or a day (`1912`, `1912-10`, `1912-10-14`), from year
  1 to 9999. Anything else is said in words, by placing the event.
- Events with the same date are in the order they were added.
- Of events placed on the same side of the same event, the newest sits closest
  to it, as the design has it.
- An event can name one note, which must be in the space. That keeps it in the
  space's world.
- The timeline switch only hides it: events are kept and can still be changed.

## Tests

[test_timeline.py](../../tests/spaces/test_timeline.py) goes through the app with
two accounts, and [test_timeline_order.py](../../tests/spaces/test_timeline_order.py)
tests the order and STOR-7 alone.
