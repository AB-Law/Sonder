# Spaces screen

Every space, at `/#spaces`, and making one from a template. Follows the
[design](../../../../docs/design/screens/spaces/README.md).

## What it does

- Lists each space with its template, whether it is kept separate and how many
  notes it has, oldest first.
- "New space" asks for a template, a name and "Keep separate", which starts on
  for Story only. The keyboard then goes to the new row.
- Offline, it says so and makes nothing.

## Decisions

- A row does not open anything yet: the overview is a later screen.
- From the design, not shown yet: when a space was last edited (the server does
  not say) and a copy of the list kept on the device.
- The note count is one request per space. That is fine for one person's spaces.

## Tests

[SpacesScreen.test.tsx](SpacesScreen.test.tsx) covers loading, empty, error,
offline and creating. [spaces.spec.ts](../../../e2e/spaces.spec.ts) is SPCE-3
in a browser.
