# Screens

One folder per screen, with its parts and tests together. They follow the
[designs](../../../docs/design/README.md).

Each folder is named after its screen. Its README, or the comment on its screen
component, says what it shows and its address. Do not list the screens here.

## Rules

- A screen imports from [shared](../shared/README.md) and
  [session](../session/README.md), never from another screen.
- Name the browser tab with `useDocumentTitle`.
- No "Continue with Google" button until Google sign-in works.

## Decisions

- [register/problems.ts](register/problems.ts) repeats the backend's limits, so
  each box can say what is wrong before anything is sent. The backend still has
  the last word.
