# Screen designs

Clickable designs for the front page, register, sign in, the daily page and the
writing screen. They are pictures you can press, not app code: nothing is saved
or sent. The web app follows them but does not import them.

## Open them

Run `python3 -m http.server 4173` in this folder and open
<http://127.0.0.1:4173>. Choose a screen, state, theme and size at the top. The
fonts come from Google here; the app should ship its own copies.

| Screen | Ink | Paper | Phone |
| --- | --- | --- | --- |
| [Front page](front-page.html) | [Ink](screens/front-page-ink.png) | [Paper](screens/front-page-paper.png) | [Phone](screens/front-page-phone.png) |
| [Register](register.html) | [Ink](screens/register-ink.png) | [Paper, errors](screens/register-paper.png) | [Phone](screens/register-phone.png) |
| [Sign in](sign-in.html) | [Ink](screens/sign-in-ink.png) | [Paper, refused](screens/sign-in-paper.png) | [Phone](screens/sign-in-phone.png) |
| [Daily page](today.html) | [Ink](screens/today-ink.png), [empty](screens/today-empty.png) | [Paper](screens/today-paper.png) | [Phone](screens/today-phone.png) |
| [Writing](writing.html) | [Ink](screens/writing-ink.png), [split, offline](screens/writing-split.png) | [Paper](screens/writing-paper.png) | [Write](screens/writing-phone.png), [map](screens/writing-map-phone.png) |

## Decisions

- **Menu:** a side panel with names, which one button hides. On a phone it is a
  bar at the bottom. [Top bar](screens/menu-top.png) and
  [always hidden](screens/menu-hidden.png) were the other options.
- **One account:** the front page offers "Create account" until one exists, then
  only "Sign in". Register then says the copy is taken.
- **Only what exists:** a menu item, or a feature on the front page, appears when
  its feature ships. Spaces and Explore join the menu later.
- **Daily page:** formatting and details stay closed until asked for. Days ahead
  cannot be opened. A dot marks a day with writing.
- **Phone:** Write and Map, no Split. The toolbar sits above the keyboard.
- **Map:** everything also works from the keyboard, and as a list.
- **Fonts:** Instrument Serif for visitors, Newsreader for writing, Inter for
  buttons and labels.

## Colours

[tokens.css](tokens.css) repeats
[theme.css](../../web/src/theme/theme.css) and proposes four more: `control`
(edges of inputs), `on-accent` (text on gold), `accent-hover` and `danger`.
Add them there with the first screen that needs them.
