# Spaces screens

Every space, at `/#spaces`, making one from a template, and one space's
overview at `/#spaces/<id>`, in [overview](overview). Both follow the
[design](../../../../docs/design/screens/spaces/README.md).

## What it does

- Lists each space with its template, whether it is kept separate and how many
  notes it has, oldest first.
- "New space" asks for a template, a name and "Keep separate", which starts on
  for Story only. The keyboard then goes to the new row.
- The overview lists each block's notes, in the space's order. "Arrange" shows
  Move up, Move down and Remove on each block; a removal can be undone.
- "+ Add block" offers the note types that have no block yet.
- Offline, both say so and change nothing.

## Decisions

- One change to the blocks is stored at a time, and the space is then read
  again. A press while one is on its way does nothing.
- Only the templates' types are headed in the plural. A type of the writer's own
  keeps its name.
- Not on the overview yet: space settings, the Timeline tab and "+ New" under a
  block.
- From the design, not shown yet: when a space was last edited (the server does
  not say) and a copy of the list kept on the device.
- The note count is one request per space. That is fine for one person's spaces.

## Tests

[SpacesScreen.test.tsx](SpacesScreen.test.tsx) covers loading, empty, error,
offline and creating, and
[SpaceScreen.test.tsx](overview/SpaceScreen.test.tsx) the overview, including
empty blocks. [space-overview.spec.ts](../../../e2e/space-overview.spec.ts)
arranges blocks by keyboard. [spaces.spec.ts](../../../e2e/spaces.spec.ts) is SPCE-3
in a browser.
