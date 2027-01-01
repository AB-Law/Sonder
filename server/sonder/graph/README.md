# Graph

Mentions, links, claims, merges and your review decisions. It is in the knowledge layer.
So far it holds links between notes, where their boxes sit on each map, and
[what AI found](found.md) in notes with your rejections, and
[merging](merging.md) of what was found, [related notes](related.md) and the
[two sets of AI results](result_sets.md), and the
[connections](connections.md) of the "Me" page, and the
[notes near a note](near.md) for its graph, and the
[views you state](stated_views.md) about topics, and the
[graph of a space](space_graph.md), and the
[graph of everything](clusters.md) in groups,
[what AI found, in a graph](finds.md), and
[possible contradictions](contradictions.md).

## Public functions

Other modules use only [service.py](service.py): the `Links` and `NoteMaps` classes,
and the data and errors in [schemas.py](schemas.py). `Findings` is described
in [found.md](found.md).

| Method | Does |
| --- | --- |
| `create(owner, NewLink)` | Stores a link you made |
| `outgoing(owner, note_id)` | A note's links, with each target's name |
| `backlinks(owner, note_id, related=False)` | What links to a note: paragraph, journal or not, last edit. Related notes only if asked for |
| `rename(owner, link_id, kind)` | Changes what the link says |
| `remove(owner, link_id)` | Deletes the link, not the notes. [AI links](found.md) |
| `forget_note(session, owner, note_id)` | For deletion: all the graph holds of it |
| `NoteMaps.place(owner, map_note_id, box)` | Remembers where a box is |
| `NoteMaps.positions(owner, map_note_id)` | The boxes placed on that map |

`read_graph_archive(session, owner)` gives an export every link, in any review
state, map position and found item, and `read_decisions` your rejections.
`restore_graph_archive` puts them back.

A link's kind is relates to (the default), causes, part of, contradicts or based
on. Only "based on" can join [two worlds](../spaces/separate_worlds.md).
`linked_outside` tells spaces which notes are linked outside a group.

## The files

- [tables.py](tables.py): the `link` table, made by migration
  [0006](../../migrations/versions/0006_links.py).
- [repository.py](repository.py): its queries.
- [maps.py](maps.py) and [map_repository.py](map_repository.py): the
  `map_position` table, one place for each box on each note's map.
- Endpoints: [api/links.py](../api/links.py) and [api/maps.py](../api/maps.py).

## Rules that must stay true

1. What you wrote and what AI inferred are stored separately.
2. Your decisions are kept, so a rebuild can replay them.
3. A link points to note IDs, never to names.
4. No account can link to, see or change another's notes or links.
5. Only a "based on" link joins two worlds, and the database refuses others.

## Decisions

- A link sent with no kind is "relates to". From a separate world to real life
  it is "based on", the only kind that can join them.
- Each link records its origin (you or AI) and review state. Links you make are
  accepted. Lists show accepted links only. AI links are accepted at once.
- The target has no foreign key, so a link outlives its target and shows as
  removed (`target_name` is null). An empty name means nothing is written yet.
- A link may record the paragraph that holds it. Removing that paragraph does
  not remove the link: whoever removes the mention removes the link.
- The device chooses the link ID, so a link sent twice is stored once.
- Deleting a note removes the links from and to it, its map and its box on other
  maps. Another note's text keeps the link's words, which the screen marks
  deleted when the API says there is no such note.
- Each note has its own map, so the same box can sit elsewhere on another.
  The open note's own box can be placed too.
- A box never placed has no position: the screen lays it out.
- The web editor keeps links in step with the text, and leaves AI links alone.
- Removing a link keeps the box's position, for when the link comes back.
- A box is saved one at a time, and the last save wins.

## Tests

[tests/graph/test_links.py](../../tests/graph/test_links.py) covers LINK-1 to
LINK-3 and two accounts.
[test_maps.py](../../tests/graph/test_maps.py) covers map positions. [test_findings.py](../../tests/graph/test_findings.py)
covers found items and REVW-1. [test_merging.py](../../tests/graph/test_merging.py) covers merging and
splitting, REVW-2 and STOR-2. [test_near.py](../../tests/graph/test_near.py)
covers GRPH-1 and GRPH-3. GRPH-2 is checked in the browser, on the
[note map](../../../web/src/screens/note/map/README.md).

## Where to look next

- [How the backend fits together](../../README.md)
