# Web app

What you see in the browser: React, TypeScript (strict), Vite and Tailwind. So far: the
front page, sign-in, writing, the daily page, search, the Library and preferences.

## Work on it

You need Node 24 (22.22+ also works) and uv. Run these in this folder:

| Command          | What it does                                       |
| ---------------- | -------------------------------------------------- |
| `npm ci`         | Install the libraries (`make setup` does this too) |
| `npm run dev`    | Open the app on <http://127.0.0.1:47310>           |
| `npm run format` | Tidy the code                                      |

Docker serves it with [Dockerfile](Dockerfile) and [nginx](nginx.conf). `make check`, from the top folder, lints, type checks, tests and builds it. To install it as an app, see [install.md](install.md).

## Calling the API

Import from [src/api/client.ts](src/api/client.ts). [Hey API](https://heyapi.dev/)
writes `src/api/generated` from the server code; git ignores it. After an API
change while `npm run dev` is running, run `npm run client`.

## Rules

- Use the theme colours (`text-ink`, `bg-panel`), never a colour code, so both
  themes keep working.
- No `any`, no `as` and no `!`. Convert data to a type where it enters.
- [ESLint](eslint.config.js) limits complexity (8), inputs (4), function length
  (60 lines) and file length (300 lines).

## Where things are

| To change               | Look in                          |
| ----------------------- | -------------------------------- |
| A screen                | [screens](src/screens/README.md) |
| Parts screens share     | [shared](src/shared/README.md)   |
| The menu around screens | [menu](src/menu/README.md)       |
| Who is signed in        | [session](src/session/README.md) |
| Colours, light and dark | [theme.css](src/theme/theme.css) |
| Which screen shows      | [App.tsx](src/App.tsx)           |
| How the app starts      | [main.tsx](src/main.tsx)         |

## Decisions

- The browser calls `/api/...` on the app's own address and the development
  server passes it to the backend, so the API needs no CORS.
- The generated folder is not linted or formatted, because it casts. The type
  check still covers it.
- Fonts are installed with the app (`@fontsource`, Open Font License), so no
  page asks another site for them.
- Hey API writes the client because it supports TypeScript 6. Its version is
  pinned. The client is not committed, as it made pull requests conflict.

## Tests

Component tests answer API calls with [fakeApi.ts](src/test/fakeApi.ts), and
[browser.ts](src/test/browser.ts) stands in for what jsdom lacks.
Each test sits beside the file it tests, as `*.test.ts` or `*.test.tsx`. Browser
tests run the whole app: see [e2e/README.md](e2e/README.md).
