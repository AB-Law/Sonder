# Screens

One folder per screen, with its parts and tests together. They follow the
[designs](../../../docs/design/README.md).

| Folder                             | Screen                                            |
| ---------------------------------- | ------------------------------------------------- |
| [front-page](front-page/README.md) | What a visitor sees first                         |
| [opening](opening)                 | Waiting for the app, or saying it does not answer |
| [register](register)               | Creates the one account, on the first run         |
| [sign-in](sign-in)                 | Signs in after that, and says how to reset        |
| [signed-in](signed-in)             | The start screen: "New note" and "Sign out"       |
| [note](note/README.md)             | Writing one note, saved as you type               |
| [today](today/README.md)           | The daily page, and moving between days           |
| [preferences](preferences)         | Time zone and light or dark, at `#preferences`    |
| [library](library/README.md)       | Collections, labels and types, at `#library`      |
| [capture](capture/README.md)       | Saves a thought to the Inbox from any screen      |
| [search](search/README.md)         | Finding notes by their words, at `#search`        |
| [inbox](inbox/README.md)           | Sorting captured thoughts, at `#inbox`            |
| [history](history/README.md)       | A note's earlier versions, and restoring one      |
| [conflict](conflict/README.md)     | Choosing between two versions of a note           |
| [spaces](spaces/README.md)         | Every space, and one space, at `#spaces`          |

## Rules

- A screen imports from [shared](../shared/README.md) and
  [session](../session/README.md), never from another screen.
- Name the browser tab with `useDocumentTitle`.
- No "Continue with Google" button until Google sign-in works.

## Decisions

- [register/problems.ts](register/problems.ts) repeats the backend's limits, so
  each box can say what is wrong before anything is sent. The backend still has
  the last word.
