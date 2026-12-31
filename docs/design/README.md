# Screen designs

Clickable designs for the front page, register, sign in, the daily page, the
writing screen, the Inbox, search, the Library, links, history, conflicts, spaces,
note status, timeline, the graph and what AI finds. They are pictures you can press, not app code: nothing is saved

## Open them

Run `python3 -m http.server 47315` in this folder and open
<http://127.0.0.1:47315>. Choose a screen, state, theme and size at the top. The
fonts come from Google here; the app should ship its own copies.

| Screen | Ink | Paper | Phone |
| --- | --- | --- | --- |
| [Front page](screens/front-page/front-page.html) | [Ink](screens/front-page/pictures/ink.png) | [Paper](screens/front-page/pictures/paper.png) | [Phone](screens/front-page/pictures/phone.png) |
| [Register](screens/account/register.html) | [Ink](screens/account/pictures/register-ink.png) | [Paper, errors](screens/account/pictures/register-paper.png) | [Phone](screens/account/pictures/register-phone.png) |
| [Sign in](screens/account/sign-in.html) | [Ink](screens/account/pictures/sign-in-ink.png) | [Paper, refused](screens/account/pictures/sign-in-paper.png) | [Phone](screens/account/pictures/sign-in-phone.png) |
| [Home](screens/home/README.md) | [Ink](screens/home/pictures/ink.png) | [Paper](screens/home/pictures/paper.png) | [Phone](screens/home/pictures/phone-ink.png) |
| [Daily page](screens/today/today.html) | [Ink](screens/today/pictures/ink.png), [empty](screens/today/pictures/empty.png) | [Paper](screens/today/pictures/paper.png) | [Phone](screens/today/pictures/phone.png) |
| [Writing](screens/writing/writing.html) | [Ink](screens/writing/pictures/ink.png), [split, offline](screens/writing/pictures/split.png) | [Paper](screens/writing/pictures/paper.png) | [Write](screens/writing/pictures/phone.png), [map](screens/writing/pictures/map-phone.png) |
| [Inbox](screens/inbox/inbox.html) | [Ink](screens/inbox/pictures/ink.png), [capture](screens/inbox/pictures/capture.png), [sort](screens/inbox/pictures/sort.png) | [Paper](screens/inbox/pictures/paper.png) | [Phone](screens/inbox/pictures/phone.png) |
| [Search](screens/search/search.html) | [Ink](screens/search/pictures/ink.png) | [Paper](screens/search/pictures/paper.png) | [Phone](screens/search/pictures/phone.png) |
| [Library](screens/library/library.html) | [Ink](screens/library/pictures/ink.png), [import](screens/library/import.md) (waiting for approval) | [Paper](screens/library/pictures/paper.png) | [Phone](screens/library/pictures/phone.png) |
| [Note types](screens/library/types.html) | [Ink](screens/library/pictures/types-ink.png) | [Paper](screens/library/pictures/types-paper.png) | [Phone](screens/library/pictures/types-phone.png) |
| [Links](screens/links/links.html) | [Ink](screens/links/pictures/ink.png), [@ picker](screens/links/pictures/picker.png) | [Paper](screens/links/pictures/paper.png) | [Phone](screens/links/pictures/phone.png), [@ picker](screens/links/pictures/picker-phone.png) |
| [Spaces](screens/spaces/README.md) (waiting for approval) | [Ink](screens/spaces/pictures/overview-ink.png) | [Paper](screens/spaces/pictures/overview-paper.png) | [Phone](screens/spaces/pictures/overview-phone-ink.png) |
| [Graph](screens/graph/README.md) (waiting for approval) | [Ink](screens/graph/pictures/item-ink.png) | [Paper](screens/graph/pictures/item-paper.png) | [Phone](screens/graph/pictures/item-phone-ink.png) |
| [Version history](screens/history/history.html) | [Ink](screens/history/pictures/ink.png) | [Paper](screens/history/pictures/paper.png) | [Phone](screens/history/pictures/phone.png) |
| [Two versions](screens/conflict/conflict.html) | [Ink](screens/conflict/pictures/ink.png) | [Paper](screens/conflict/pictures/paper.png) | [Phone](screens/conflict/pictures/phone.png) |
| [AI settings](screens/ai/settings.html) | [Ink](screens/ai/pictures/settings-ink.png), [limit reached](screens/ai/pictures/settings-cap.png), [local AI off](screens/ai/pictures/settings-local-off.png), [no key](screens/ai/pictures/settings-no-key.png) | [Paper](screens/ai/pictures/settings-paper.png) | [Phone](screens/ai/pictures/settings-phone.png) |
| [Who may read a note](screens/ai/privacy.html) | [Ink](screens/ai/pictures/privacy-ink.png), [choices](screens/ai/pictures/privacy-choices.png), [warning](screens/ai/pictures/privacy-warning.png), [private link](screens/ai/pictures/privacy-link.png), [waiting](screens/ai/pictures/privacy-waiting.png) | [Paper](screens/ai/pictures/privacy-paper.png) | [Phone](screens/ai/pictures/privacy-phone.png), [warning](screens/ai/pictures/privacy-warning-phone.png) |
| [What AI found](screens/ai/found.html) | [Ink](screens/ai/pictures/found-ink.png), [whole panel](screens/ai/pictures/found-panel.png), [map](screens/ai/pictures/found-map.png), [waiting](screens/ai/pictures/found-waiting.png) | [Paper](screens/ai/pictures/found-paper.png) | [Phone](screens/ai/pictures/found-phone.png) |
| [Search by meaning](screens/ai/meaning.html) | [Ink](screens/ai/pictures/meaning-ink.png), [local AI off](screens/ai/pictures/meaning-local-off.png) | [Paper](screens/ai/pictures/meaning-paper.png) | [Phone](screens/ai/pictures/meaning-phone.png) |
| [Review](screens/ai/review.html) | [Ink](screens/ai/pictures/review-ink.png), [unsure match](screens/ai/pictures/review-match.png), [merge by hand](screens/ai/pictures/review-merge.png), [decided](screens/ai/pictures/review-decided.png), [empty](screens/ai/pictures/review-empty.png) | [Paper](screens/ai/pictures/review-paper.png) | [Phone](screens/ai/pictures/review-phone.png) |
| [Read everything again](screens/ai/rebuild.html) | [Ink, compare](screens/ai/pictures/rebuild-ink.png), [start](screens/ai/pictures/rebuild-start.png), [progress](screens/ai/pictures/rebuild-running.png), [confirm](screens/ai/pictures/rebuild-sure.png) | [Paper](screens/ai/pictures/rebuild-paper.png) | [Phone](screens/ai/pictures/rebuild-phone.png), [start](screens/ai/pictures/rebuild-start-phone.png) |
| [Your views over time](screens/views/README.md) (waiting for approval) | [Ink](screens/views/pictures/ink.png) | [Paper](screens/views/pictures/paper.png) | [Phone](screens/views/pictures/phone-ink.png) |
| [Space notes](screens/status/status.html) | [Ink](screens/status/pictures/ink.png) | [Paper](screens/status/pictures/paper.png) | [Phone](screens/status/pictures/phone.png) |
| [Note status](screens/status/note.html) | [Ink](screens/status/pictures/note-ink.png) | [Paper](screens/status/pictures/note-paper.png) | [Phone](screens/status/pictures/note-phone.png) |
| [Timeline](screens/timeline/timeline.html) | [Ink](screens/timeline/pictures/ink.png), [circle refused](screens/timeline/pictures/circular.png) | [Paper](screens/timeline/pictures/paper.png) | [Phone](screens/timeline/pictures/phone.png) |
| [Assistant](screens/assistant/README.md) (waiting for approval) | [Ink](screens/assistant/pictures/ink.png) | [Paper](screens/assistant/pictures/paper.png) | [Phone](screens/assistant/pictures/phone-ink.png) |

## Folders

| Folder | What is in it |
| --- | --- |
| `index.html` | Start here: shows any screen, theme, size and state |
| `screens/` | One folder per screen, with its page, styles, script and pictures |
| `shared/` | Colours, menu and editor used by several screens |
| `review/` | Only runs `index.html`. Not part of the design |

## Decisions

What is settled about each screen is in [decisions.md](decisions.md).

## Colours

[tokens.css](shared/tokens.css) repeats
[theme.css](../../web/src/theme/theme.css). The app now has all of them,
including `control` (edges of inputs), `on-accent` (text on gold),
`accent-hover` and `danger`.
