# What AI found, in a graph

The people, places and ideas with no note, for the graph views' "Show what AI
found" (GR-9). `POST /graph/finds` in
[api/features/graph_finds.py](../api/features/graph_finds.py). No AI is called,
and nothing is stored.

## Public functions

`GraphFinds.of_notes(owner, note_ids, other_dots=0)` in
[finds_service.py](finds_service.py) takes the notes a graph has drawn, the
middle one first, and gives:

- `items`: ID, kind, name and `joins`, one for each drawn note that mentions
  it, with that paragraph's words. The most mentioned first.
- `total`: how many there are.

## Rules that must stay true

1. Only finds of the first note's world, from drawn notes of that world.
2. A find you rejected in a note is not shown from that note. Taking the
   rejection back shows it again once it is stored again.
3. A find with a note is left out: a note of that world has one of its names, or
   you answered that a name is that note.
4. No more than 500 dots: the finds get what the notes and `other_dots` leave.
5. Another account's notes and finds are not there.

## Decisions

- The screen says which notes it drew, so one route serves every graph view and
  the finds always join dots that are there.
- A mention whose words are no longer in its paragraph is left out.
- A journal page's finds are shown: this is your own screen, and nothing is sent
  anywhere.
- The screen, not the server, hides finds under a type or tag filter, or "Mine".

## Tests

[test_finds.py](../../tests/graph/test_finds.py) covers GRPH-8 and the rules.
