# Session

Knows who is at the browser and makes the account calls.

- [accountApi.ts](accountApi.ts) turns each reply into a named outcome, such as
  `wrong` or `unreachable`. Screens never read status codes.
- [useSession.ts](useSession.ts) holds which of those the app is showing.
- [address.ts](address.ts) says whether a visitor asked for a form.

## Decisions

- The sign-in is a cookie that scripts cannot read, so the app asks the API who
  is signed in each time it opens.
- What the API says picks the screen. A visitor sees the front page until the
  address is `#register` or `#sign-in`, so Back works without a router. Signing
  out goes to `#sign-in`.

## Tests

[App.test.tsx](../App.test.tsx) and the screen tests.
