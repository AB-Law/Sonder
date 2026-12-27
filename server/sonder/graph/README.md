# Graph

Mentions, links, claims, merges and your review decisions. It is in the knowledge layer.
So far it holds links between notes.

## Public functions

Other modules use only [service.py](service.py): the `Links` class, and the data
and errors in [schemas.py](schemas.py).

| Method | Does |
| --- | --- |
| `create(owner, NewLink)` | Stores a link you made |
| `outgoing(owner, note_id)` | A note's links, with each target's name |
| `backlinks(owner, note_id)` | What links to a note, with the paragraph |
| `rename(owner, link_id, kind)` | Changes what the link says |
| `remove(owner, link_id)` | Deletes the link, not the notes |

A link's kind is relates to (the default), causes, part of or contradicts.

## The files

- [tables.py](tables.py): the `link` table, made by migration
  [0006](../../migrations/versions/0006_links.py).
- [repository.py](repository.py): its queries.
- Endpoints: [api/links.py](../api/links.py).

## Rules that must stay true

1. What you wrote and what AI inferred are stored separately.
2. Your decisions are kept, so a rebuild can replay them.
3. A link points to note IDs, never to names.
4. No account can link to, see or change another's notes or links.

## Decisions

- Each link records its origin (you or AI) and review state. Links you make are
  accepted. Lists show accepted links only. Nothing makes AI links yet.
- The target has no foreign key, so a link outlives its target and shows as
  removed (`target_name` is null). An empty name means nothing is written yet.
- A link may record the paragraph that holds it. Removing that paragraph does
  not remove the link: whoever removes the mention removes the link.
- The device chooses the link ID, so a link sent twice is stored once.
- Deleting a note (not built yet) has to remove the links that start from it.

## Tests

[tests/graph/test_links.py](../../tests/graph/test_links.py) covers LINK-1 to
LINK-3 and two accounts. Still to come: REVW-1, REVW-2 and GRPH-1 to GRPH-3.

## Where to look next

- [How the backend fits together](../../README.md)
