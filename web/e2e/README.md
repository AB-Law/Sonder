# Browser tests

[Playwright](https://playwright.dev/) opens a real Chromium browser and uses the
app the way a person would. It starts its own API and web app, on ports 47314 and
47313, with its own database `sonder_e2e`, emptied before every run. Your account
and notes are never touched.

## Run them

Do `make setup` once. It also downloads the browser. On Linux, you may also need
`npx playwright install-deps chromium` in `web/`. Then, with Docker running:

| Where      | Command              | What it does                            |
| ---------- | -------------------- | --------------------------------------- |
| top folder | `make e2e`           | Starts the database and runs every test |
| `web/`     | `npm run e2e`        | Runs the tests, database already up     |
| `web/`     | `npm run e2e:ui`     | Opens a window to watch each step       |
| `web/`     | `npm run e2e:report` | Opens the report of the last run        |

## Read the result

- `✓` passed, `✘` failed. A failure shows the line, what was expected and what
  was on the page.
- The report keeps a **trace** of each failed test: a recording with a picture
  of the page at every step. Open the test in the report and click the trace.
- On a pull request, a failed run attaches the report as `playwright-report` at
  the bottom of the workflow run page. Download it, unzip it, then run
  `npx playwright show-report <folder>` in `web/`.
- "Timed out waiting for webServer" means a program did not start. Check that
  the database is up: `make db`.

## Add a test

Create `<feature>.spec.ts` in this folder. [smoke.spec.ts](smoke.spec.ts) is the
example. Find things the way a user does (`getByRole`, `getByLabel`,
`getByText`), and use `await expect(...)`, which waits for the page. Never add a
fixed pause.

GitHub runs the tests in two halves, each on an empty database, so a test must
not need what another file made. Start with `signIn` from
[signIn.ts](signIn.ts), which makes the account if there is none.

## Settings

[playwright.config.ts](../playwright.config.ts) holds the addresses, the browser
and what gets started. The API is started by
[e2e_api.py](../../server/tests/e2e_api.py).
