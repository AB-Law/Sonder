# Writing with no connection

"Offline" means Sonder's own program is not answering. Writing goes on, and is
sent when it answers again, even after the browser was closed in between.

## The files

- [noteSaver.ts](noteSaver.ts): when to send, and what to send again.
- [savers.ts](savers.ts): one saver for each note, whether or not it is on
  screen.
- [keeping.ts](keeping.ts): keeps unsent text, and warns if it could not.
- [unsentStore.ts](../../shared/unsentStore.ts): the browser's storage.

## Rules that must stay true

1. Each change is on the device before it is sent.
2. A save keeps its version ID until it is answered, so it is stored once.
3. Only the account that wrote a text sends it.
4. Text the server does not have is never removed from the device.

## Decisions

- `localStorage`, because it is written at once. It holds journal pages too, not
  encrypted, on the same computer as the database, until they are sent.
- One entry for each tab and note, so two tabs cannot overwrite each other. A
  browser lock stops a tab taking over another open tab's entry.
- A conflict found while the note was closed is told when it is next opened.
- While two versions wait, the note links to
  [choosing between them](../conflict/README.md).
- Loading the app needs its web server. Without the API it shows "not
  answering", asks again by itself, then sends what was waiting.
- Pictures, links to new notes, labels and capture still need a connection.

## Tests

[savers.test.ts](savers.test.ts), [noteSaver.test.ts](noteSaver.test.ts) and
[offline.spec.ts](../../../e2e/offline.spec.ts) (SAVE-2).
