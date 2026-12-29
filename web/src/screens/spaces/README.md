# Spaces screens

Every space, at `/#spaces`, making one from a template, and one space's
overview at `/#spaces/<id>`, in [overview](overview), with its timeline at
`/#spaces/<id>/timeline`, in [timeline](timeline). They follow the
[design](../../../../docs/design/screens/spaces/README.md).

## What it does

- Lists each space with its template, whether it is kept separate and how many
  notes it has, oldest first.
- "New space" asks for a template, a name and "Keep separate", which starts on
  for Story only. The keyboard then goes to the new row.
- The overview lists each block's notes, in the space's order. "Arrange" shows
  Move up, Move down and Remove on each block; a removal can be undone.
- "+ Add block" offers the note types that have no block yet.
- While status labels are on, each note shows its status and a list filters
  by it.
- "+ New" under a block makes a note of that type in the space and opens it.
- "Space settings" renames, keeps separate, switches status labels and the
  timeline, and removes the space. Shared notes are listed to be taken out.
- The timeline, shown as a tab while switched on, lists events earliest first.
  "Add event" and "Change" open one form: a date, or before or after another
  event. A circle is refused.
- Offline, each says so and changes nothing.

## Decisions

- One change to the blocks is stored at a time, and the space is then read
  again. A press while one is on its way does nothing.
- Only the templates' types are headed in the plural. A type of the writer's own
  keeps its name.
- Keep separate and Remove ask first. The design's choice to copy a shared note
  is not built, as the server does not copy.
- A date is typed as "14 October 1912", "October 1912" or "1912".
- From the design, not shown yet: when a space was last edited (the server does
  not say) and a copy of the list kept on the device.
- The note count is one request per space. That is fine for one person's spaces.

## Tests

[SpacesScreen.test.tsx](SpacesScreen.test.tsx) covers loading, empty, error,
offline and creating, and
[SpaceScreen.test.tsx](overview/SpaceScreen.test.tsx) the overview, including
empty blocks. [SpaceSettings.test.tsx](overview/SpaceSettings.test.tsx) covers
settings and new notes. [space-overview.spec.ts](../../../e2e/space-overview.spec.ts)
arranges blocks by keyboard. [TimelineScreen.test.tsx](timeline/TimelineScreen.test.tsx)
and [timeline.spec.ts](../../../e2e/timeline.spec.ts) cover the timeline. [spaces.spec.ts](../../../e2e/spaces.spec.ts) is SPCE-3
in a browser.
