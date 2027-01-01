# Home

The first screen after signing in, at `/`. It follows the
[design](../../../../docs/design/screens/home/README.md) and reads from the
[Home API](../../../../server/sonder/assistant/home.md).

## What is on it

- Today's journal page: its first line, and a link to open or start it.
- Recent work and unfinished ideas. "Show more" reads the rest of the ideas.
- The top three connections from "Me", with both quotes and a link there.
- How many thoughts wait in the Inbox, with the newest of them.
- "New note" beside today's page, which alone has the gold button.

## Decisions

- On a wide screen, recent work is the left column, and the Inbox, unfinished
  ideas and connections are the right one. A narrow screen stacks them.
- Empty sections are left out. With nothing to list, one short note says what
  will appear.
- It waits for the preferences, because the first time they save the time zone
  that says which day it is.
- Without a connection it shows the page as last read, kept in memory only,
  because it holds journal writing.
- Connections are read on their own, after the page. Offline they are left out,
  as in the design. A quote is named by its note, as on "Me".

## Tests

[HomeScreen.test.tsx](HomeScreen.test.tsx) and
[home.spec.ts](../../../e2e/home.spec.ts).
