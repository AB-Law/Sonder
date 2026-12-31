# Home

The first screen after signing in, at `/`. It follows the
[design](../../../../docs/design/screens/home/README.md) and reads from the
[Home API](../../../../server/sonder/assistant/home.md).

## What is on it

- Today's journal page: its first line, and a link to open or start it.
- Recent work and unfinished ideas. "Show more" reads the rest of the ideas.
- "New note" at the top and "Sign out" at the foot.

## Decisions

- Empty sections are left out. With nothing to list, one short note says what
  will appear.
- It waits for the preferences, because the first time they save the time zone
  that says which day it is.
- Without a connection it shows the page as last read, kept in memory only,
  because it holds journal writing.
- Connections from "Me" are not on it yet (issue #271).

## Tests

[HomeScreen.test.tsx](HomeScreen.test.tsx) and
[home.spec.ts](../../../e2e/home.spec.ts).
