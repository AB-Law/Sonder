# Spaces screens

Every space, at `/#spaces`, setting up a new one, and one space's
overview at `/#spaces/<id>`, in [overview](overview), with its timeline at
`/#spaces/<id>/timeline`, in [timeline](timeline), and its graph at
`/#spaces/<id>/graph`, in [graph](graph). They follow the
[design](../../../../docs/design/screens/spaces/README.md).

## What it does

- Lists each space as a project, oldest first: its template if it has one,
  whether it is kept separate, how many notes it has, when one was last edited,
  what its overview blocks hold and its latest notes.
- "New space" asks for a name, what you are building, its kinds of notes and
  switches, all off. Nothing is picked for you. Focus then goes to the new row.
- The overview lists each block's notes, in the space's order. "Arrange" shows
  Move up, Move down and Remove on each block; a removal can be undone.
- "+ Add block" offers the note types that have no block yet.
- While status labels are on, each note shows its status and a list filters
  by it.
- "+ New" under a block makes a note of that type in the space and opens it.
- "Space settings" renames, changes the description and the kinds, keeps
  separate, switches status labels and the
  timeline, and removes the space. Shared notes are listed, each to be copied
  into the space or taken out of it, and then it is kept separate.
- The timeline, shown as a tab while switched on, lists events earliest first.
  "Add event" and "Change" open one form: a date, or before or after another
  event. A circle is refused.
- The Graph tab shows the space's notes and the links among them, nothing from
  outside it, with the [shared graph](../../shared/graph/README.md).
- Offline, each says so and changes nothing.

## Decisions

- The graph design's "Show what AI found" switch is a later task.
- One change to the blocks is stored at a time, and the space is then read
  again. A press while one is on its way does nothing.
- Only the templates' types are headed in the plural. A type of the writer's own
  keeps its name.
- Keep separate and Remove ask first. Shared notes are all chosen for at once,
  and nothing changes until every one is settled. A note in another space starts
  on "Take out", and the others on "Copy".
- A date is typed as "14 October 1912", "October 1912" or "1912".
- From the design, not shown yet: a copy of the list kept on the device.
- The list is one request; the server reads each space in turn, which is fine
  for one person's spaces.

## Tests

[SpacesScreen.test.tsx](SpacesScreen.test.tsx) covers loading, empty, error,
offline and creating, and
[SpaceScreen.test.tsx](overview/SpaceScreen.test.tsx) the overview, including
empty blocks. [SpaceSettings.test.tsx](overview/SpaceSettings.test.tsx) covers
settings and new notes. [space-overview.spec.ts](../../../e2e/space-overview.spec.ts)
arranges blocks by keyboard. [TimelineScreen.test.tsx](timeline/TimelineScreen.test.tsx)
and [timeline.spec.ts](../../../e2e/timeline.spec.ts) cover the timeline. [space-split.spec.ts](../../../e2e/space-split.spec.ts) copies a shared note
by keyboard. [spaces.spec.ts](../../../e2e/spaces.spec.ts) is SPCE-3
in a browser.
[SpaceGraphScreen.test.tsx](graph/SpaceGraphScreen.test.tsx) and
[space-graph.spec.ts](../../../e2e/space-graph.spec.ts) (GRPH-3) cover the graph.
