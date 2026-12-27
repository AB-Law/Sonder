# Front page

What a visitor sees first: what Sonder does, and the way in. It follows the
[design](../../../../docs/design/screens/front-page/front-page.html).

| File or folder                             | What it is                           |
| ------------------------------------------ | ------------------------------------ |
| [FrontPageScreen.tsx](FrontPageScreen.tsx) | Puts the page together               |
| [sections](sections)                       | One file per part of the page        |
| [note-web](note-web)                       | The example notes that grow and link |
| [content.ts](content.ts)                   | The words of the two lists           |
| [accountLinks.ts](accountLinks.ts)         | "Create account" or "Sign in"        |
| [layout.ts](layout.ts)                     | Class names the sections share       |

## Decisions

- What is described but not built yet is marked "Coming later". The design notes
  say a feature appears when it ships, which would leave this page nearly empty.
  When one ships, remove its `later` in `content.ts`.
- "Create account" shows until the copy has its account, then only "Sign in".
- The notes are examples written for this page. Nothing comes from your writing.
- The notes grow once, when first seen. With reduced motion they stand still,
  and there is a button to pause the travelling lights.

## Tests

[FrontPageScreen.test.tsx](FrontPageScreen.test.tsx), and on a phone's screen
[front-page.spec.ts](../../../e2e/front-page.spec.ts). Waiting and "not
answering" are the [opening](../opening) screen, tested in
[App.test.tsx](../../App.test.tsx).
