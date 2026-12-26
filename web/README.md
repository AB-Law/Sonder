# Web app

What you see in the browser: React, TypeScript (strict), Vite and Tailwind. It
has no real screens yet.

## Work on it

You need Node 24 (22.22 or later also works). Run these in this folder:

| Command          | What it does                                       |
| ---------------- | -------------------------------------------------- |
| `npm ci`         | Install the libraries (`make setup` does this too) |
| `npm run dev`    | Open the app on <http://127.0.0.1:5173>            |
| `npm run format` | Tidy the code                                      |

`make check`, from the top folder, lints, type checks, tests and builds it.

## Rules

- Use the theme colours (`text-ink`, `bg-panel`), never a colour code, so both
  themes keep working.
- No `any`, no `as` and no `!`. Convert data to a type where it enters.
- [ESLint](eslint.config.js) limits complexity (8), inputs (4), function length
  (60 lines) and file length (300 lines).

## Where things are

| To change               | Look in                          |
| ----------------------- | -------------------------------- |
| Colours, light and dark | [theme.css](src/theme/theme.css) |
| What the page shows     | [App.tsx](src/App.tsx)           |
| How the app starts      | [main.tsx](src/main.tsx)         |

## Decisions

- Light and dark follow the computer's setting. `data-theme="light"` or `"dark"`
  on the page element overrides it.
- TypeScript stays on 6.0, because the type-aware lint rules do not yet support
  version 7.

## Tests

Each test sits beside the file it tests, as `*.test.ts` or `*.test.tsx`.
[theme.test.ts](src/theme/theme.test.ts) checks that text is readable in both
themes.

Browser tests run the whole app: see [e2e/README.md](e2e/README.md).
