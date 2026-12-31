# The graph of a space

The data for one space's graph (GR-4): the notes in it and the accepted links
among them. `GET /spaces/{space_id}/graph` in
[api/features/space_graph.py](../api/features/space_graph.py). No AI is called,
and nothing is stored.

`POST /spaces/{space_id}/graph/find` answers where a name is, when it is not on
the page drawn. It is a POST so that the words stay out of access logs.

## Public functions

`SpaceGraphs.of_notes(owner, members, after=0, filters=None)` in
[space_graph_service.py](space_graph_service.py) gives:

- `notes`: ID, name, type and tags, best first. Never more than 500.
- `links`: every accepted link between those notes, as [near.md](near.md) has it.
- `total`: how many notes the filters leave.
- `next`: send it as `after` for the next ones, or null.

`SpaceGraphs.find(owner, members, name, filters=None)` gives the best note with
those letters in its name and the `after` that draws it, or None.

`members` are the notes in the space, which the API asks the
[spaces](../spaces/graph_members_service.py) module for: the two modules share
a layer. The search and filters are those of [near.md](near.md).

## Rules that must stay true

1. Only notes in the space are given, and only links with both ends among them.
   So a separate space shows nothing from another world.
2. Rejected links, deleted notes and another account's notes are not there.
3. Best first: with your link, then only AI's, then none; then the most linked
   within the space; then by ID, so the order is the same every time.

## Decisions

- A note with no links is shown: it is in the space.
- A link to a note outside the space is not drawn and does not count.
- A link filter leaves only the notes that have such a link in the space.
- A next page is the next 500 notes. A link between notes on two pages is drawn
  on neither.

## The files

- [space_rank.py](space_rank.py): the order, with no database.
- [drawn_links.py](drawn_links.py): the links of a page, shared with the graph
  around a note.

## Tests

[test_space_graph.py](../../tests/graph/test_space_graph.py) covers GRPH-3, a
note in two shared spaces, a second account, a removed space and the filters.
[test_space_rank.py](../../tests/graph/test_space_rank.py) covers the order.
