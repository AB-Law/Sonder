# Read everything again

Settings, AI, at `#preferences/ai/rebuild`, after the
[design](../../../../../docs/design/screens/ai/rebuild.html). The server side is
[rebuild.md](../../../../../server/sonder/extraction/rebuild.md).

Each file says what it is; [RebuildScreen.tsx](RebuildScreen.tsx) is the start.

## Rules that must stay true

1. Nothing is started, thrown away or replaced without a press of its button,
   and the last two ask first.
2. The cost is shown before reading starts.

## Decisions

- While it reads, the screen asks how far it is every few seconds. The
  comparison is read once, because the server works it out by trying the switch.
- A paused or stopped reading has "Go on from here". The server also tries
  again by itself, but up to an hour later.
- Time left is shown only for the computer's own model, from the server's rough
  figure.

## Tests

[RebuildScreen.test.tsx](RebuildScreen.test.tsx).
