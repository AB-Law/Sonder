# Session

Knows who is at the browser and makes the account calls.

- [accountApi.ts](accountApi.ts) turns each reply into a named outcome, such as
  `wrong` or `unreachable`. Screens never read status codes.
- [useSession.ts](useSession.ts) holds which of those the app is showing.
- [address.ts](address.ts) says whether a form or the preferences were asked
  for.
- [preferencesApi.ts](preferencesApi.ts) and
  [usePreferences.ts](usePreferences.ts) read and save the theme and time zone.
  The first time, they save this computer's time zone.

## Decisions

- While the app does not answer, it is asked again every few seconds.
- The sign-in is a cookie that scripts cannot read, so the app asks the API who
  is signed in each time it opens.
- What the API says picks the screen. A visitor sees the front page until the
  address is `#register` or `#sign-in`, so Back works without a router. Signing
  out goes to `#sign-in`.

## Tests

[App.test.tsx](../App.test.tsx) and the screen tests.
