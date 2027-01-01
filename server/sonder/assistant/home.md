# Home

The data for the Home page. It reads, never writes, and calls no model.

## Public functions

`Home` in [home_service.py](home_service.py). `page(owner)` answers today,
recent work and the first unfinished ideas. `unfinished(owner, skip, limit)`
answers more of them. The routes are in
[api/features/home.py](../api/features/home.py): `GET /home` and
`GET /home/unfinished`. Without a saved time zone `GET /home` answers 409.

`TopConnections` in
[home_connections_service.py](home_connections_service.py) answers the
connections, at `GET /home/connections?local_runs=true`.

It reads notes through [recent_service.py](../notes/recent_service.py) and
spaces through [membership_service.py](../spaces/membership_service.py).

## What is listed

- **Today:** the date in your time zone, and the first line of its journal page
  if it has writing. Reading Home creates no page.
- **Recent work:** the 10 notes and journal pages edited last, each with a line
  of its writing. Not the Inbox, and not notes with no words.
- **Unfinished ideas**, newest first: Inbox thoughts captured 3 or more days ago,
  and drafts in a space not edited for 14 days. See
  [unfinished.py](unfinished.py).
- **Connections:** the 3 newest from "Me" that are not rejected. Kept ones count.

## Decisions

- A note counts as a draft only in a space with status labels on. Every note in
  a space is stored as a draft, but with labels off you never see that.
- "Touched" means the text was saved. Changing a label or a type does not count.
- A note that is a draft in several spaces is listed once, under the oldest.
- "Show more" uses a count to skip, not a cursor: the list is worked out whole
  each time, and is short.
- Home lists your own notes from any world, and never links across them.
- Home finds no connections and answers none. While AI on this computer is off it
  shows no unanswered one from private notes, as "Me" does. The web app says
  whether it is on, so this module asks no model server.

## Tests

[test_home.py](../../tests/assistant/test_home.py) covers HOME-1, HOME-2,
HOME-3 and HOME-9 with two accounts.
[test_home_speed.py](../../tests/assistant/test_home_speed.py) keeps `GET /home`
under half a second with 5,000 notes.
[test_home_connections.py](../../tests/assistant/test_home_connections.py)
covers HOME-6.
