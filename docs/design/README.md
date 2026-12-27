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
| [Front page](screens/front-page/front-page.html) | [Ink](screens/front-page/pictures/ink.png) | [Paper](screens/front-page/pictures/paper.png) | [Phone](screens/front-page/pictures/phone.png) |
| [Register](screens/account/register.html) | [Ink](screens/account/pictures/register-ink.png) | [Paper, errors](screens/account/pictures/register-paper.png) | [Phone](screens/account/pictures/register-phone.png) |
| [Sign in](screens/account/sign-in.html) | [Ink](screens/account/pictures/sign-in-ink.png) | [Paper, refused](screens/account/pictures/sign-in-paper.png) | [Phone](screens/account/pictures/sign-in-phone.png) |
| [Daily page](screens/today/today.html) | [Ink](screens/today/pictures/ink.png), [empty](screens/today/pictures/empty.png) | [Paper](screens/today/pictures/paper.png) | [Phone](screens/today/pictures/phone.png) |
| [Writing](screens/writing/writing.html) | [Ink](screens/writing/pictures/ink.png), [split, offline](screens/writing/pictures/split.png) | [Paper](screens/writing/pictures/paper.png) | [Write](screens/writing/pictures/phone.png), [map](screens/writing/pictures/map-phone.png) |

## Folders

| Folder | What is in it |
| --- | --- |
| `index.html` | Start here: shows any screen, theme, size and state |
| `screens/` | One folder per screen, with its page, styles, script and pictures |
| `shared/` | Colours, menu and editor used by several screens |
| `review/` | Only runs `index.html`. Not part of the design |

## Decisions

- **Menu:** a side panel with names. One button [hides it](screens/today/pictures/menu-hidden.png)
  and brings it back. On a phone it is a bar at the bottom. A top bar was
  rejected.
- **One account:** the front page offers "Create account" until one exists, then
  only "Sign in". Register then says the copy is taken.
- **Google sign-in later:** its button goes under the sign-in form, after "or".
  [The picture](screens/account/pictures/sign-in-google-later.png) shows the room
  kept for it. Leave it out of the app until it works.
- **Only what exists:** a menu item, or a feature on the front page, appears when
  its feature ships. Spaces and Explore join the menu later.
- **Daily page:** formatting and details stay closed until asked for. Days ahead
  cannot be opened. A dot marks a day with writing.
- **Phone:** Write and Map, no Split. The toolbar sits above the keyboard.
- **Map:** everything also works from the keyboard, and as a list.
- **Fonts:** Instrument Serif for visitors, Newsreader for writing, Inter for
  buttons and labels.

## Colours

[tokens.css](shared/tokens.css) repeats
[theme.css](../../web/src/theme/theme.css) and proposes four more: `control`
(edges of inputs), `on-accent` (text on gold), `accent-hover` and `danger`.
Add them there with the first screen that needs them.
