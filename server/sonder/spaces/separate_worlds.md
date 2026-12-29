# Separate worlds

A space that is kept separate has a world of its own, whose ID is the space's.
Everything else is real life. A story starts separate; other templates do not.

## Rules that must stay true

1. A note in a separate space is in that world, and in no other space.
2. Only a "based on" link joins two worlds.
3. The database refuses anything else, even written to it directly, and even
   when two changes are made at the same moment. The checks are in migration
   [issue171](../../migrations/versions/issue171_separate_worlds.py).

## What the app does

| You | It |
| --- | --- |
| Turn on keep separate | Moves the space's notes to its world, or lists those shared |
| Choose for shared notes | Copies or takes out each, then separates, or changes nothing |
| Add a note to a separate space | Moves it to that world, or says why it is shared |
| Add it with `?move=true` | First takes it out of its other spaces; refused, nothing changes |
| Take a note out of one | Returns it to real life, if nothing in the world links to it |
| Remove one | Refuses while it holds notes |
| Type @ in its note | Offers its notes, then real life ones as "Based on" |
| Create a note with @ | Puts the new note in the space |

A note is shared if it is also in another space, is a journal page, or is linked
to a note that would stay behind. Splitting is up to you: copy it into this
space, take it out of this space, or remove what shares it. Nothing is copied
or removed unless you choose it.

## Copies

- A copy is a new note with the latest text, pictures, type and values. It
  takes the original's place in the space, its events included. The original is
  unchanged.
- It starts with no earlier versions, tags, collections or map places.
- It is never less private than the original, so a copy of a journal page stays
  on this device.
- A link in a copy to another note being copied points at that copy.
- A note that stays in the space and links to one that was copied is now linked
  outside, so it is listed to be chosen too.

## Decisions

- Keep separate cannot be turned off.
- A rejected suggestion is not a link, so it may span worlds and is kept.
- A link to a deleted note shares nothing.
- Search shows notes from every world, each labelled with its spaces.
- AI reading keeps what it finds in the note's own world.
- There are no merges yet. The task that adds them has to refuse one across
  worlds in the database too.
- Story spaces that already held notes were left as they were.

## Endpoints

`PUT /spaces/{id}/separate` turns it on, through
[splitting_service.py](splitting_service.py). It takes `choices`, by note ID, each
`copy` or `take_out`; all of them happen or none. A refusal for shared notes is a 409
with `shared`: each note's ID, name and `reasons` (`other_space`, `journal`,
`linked`). Adding a note answers the same way. `POST /inbox/{id}/sort` with a
`space_id` does too, and then sorts nothing.
