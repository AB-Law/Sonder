# The graph of everything

All your notes in groups, so that the graph stays readable (GR-6).
[api/features/clusters.py](../api/features/clusters.py) has the routes. No AI is
called, no library is used and nothing is stored: it is worked out when asked.

| Route | Gives |
| --- | --- |
| `GET /graph/clusters` | The groups, each with a kind, name and count, and the links between them |
| `GET /graph/clusters/{group_id}` | One group's notes, the links among them and their links into other groups |
| `POST /graph/clusters/find` | The group and page where a name is. A POST so that the words stay out of access logs |

The search and filters are those of [near.md](near.md).

## Public functions

`ClusterGraphs` in [cluster_service.py](cluster_service.py) has `groups`,
`opened` and `find`. `separate` is each separate space's name by its world's ID,
which the API asks [spaces](../spaces/graph_members_service.py) for.

## Rules that must stay true

1. The same links give the same groups, whatever order they are read in.
2. Notes of different worlds are never in one group. A link that leaves a world,
   which only "based on" does, groups nothing and is not counted or drawn.
3. No answer has more than 500 notes or groups: 100 groups, or 400 notes of an
   open group, so that the open group and the closed ones fit in one drawing.
4. Rejected links, deleted notes and another account's notes are not there,
   nor is a journal page with no words and no links.
5. A counted line says if every link in it is AI's, and is then drawn as AI's.

## Decisions

- Real life is split by the Louvain method: notes that link more to each other
  than to the rest. Each group's notes reach each other through its own links.
- A separate space is one group, named after the space.
- Notes of real life with no links are one group, `unlinked`, with no name.
- A linked group is named after its most linked note, whose ID is also the
  group's. A new link can therefore change a group's ID, and then the old one is
  not found.
- Type and tag filters change which notes show and count, not how they are
  grouped. So a group can be named after a note that is filtered out. A link
  filter changes the grouping too, and leaves only notes with such a link.
- Groups are largest first. Notes in a group are ordered as in a
  [space's graph](space_graph.md), by all their links, those to other groups
  included.
- Links between groups are given for one page of groups only.
- The split of the last few sets of links is kept in memory, so opening a group
  does not do it again. It is keyed by the links themselves, so it cannot be out
  of date. The first opening after a restart does the split, and takes longer.

## The files

- [clusters.py](clusters.py): the Louvain method.
- [cluster_grouping.py](cluster_grouping.py): worlds, unlinked notes, names and
  order, with no database.
- [cluster_schemas.py](cluster_schemas.py): the data.

## Tests

[test_clusters.py](../../tests/graph/test_clusters.py) covers the grouping.
[test_cluster_graph.py](../../tests/graph/test_cluster_graph.py) covers two
worlds, a second account, a deleted note and the filters.
[test_cluster_speed.py](../../tests/graph/test_cluster_speed.py) times 5,000
notes and 30,000 links.
