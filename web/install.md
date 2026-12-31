# Install it as an app

In Edge or Chrome, open Sonder and use the install button in the address bar.
It then has its own icon and window. The browser offers this on `127.0.0.1`
and `localhost`, and elsewhere only over HTTPS.

## What it needs

[public](public) holds the manifest and the icons. The icons are the letter S of
Instrument Serif in the theme's gold on its dark page colour.
[index.html](index.html) links them, and has the title bar's colours, which
[useTheme.ts](src/theme/useTheme.ts) switches with the theme.

There is no service worker, so the app still needs its server.

## Tests

[install.spec.ts](e2e/install.spec.ts) asks Chromium what would stop it being
installed, and closes the window straight after typing. Installing itself is
checked by hand.
