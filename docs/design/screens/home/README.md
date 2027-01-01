# Home

Part of [Screen designs](../../README.md). **Approved.** Design for
issue #268; the feature is #32.

## Open it

Run `python3 -m http.server 4173` in `docs/design`, open
<http://127.0.0.1:4173> and choose "Home". "Show more" works.

## Pictures

| State | Computer | Phone |
| --- | --- | --- |
| The whole page | [Ink](pictures/whole-ink.png) | [Ink](pictures/whole-phone-ink.png) |
| As it opens | [Ink](pictures/ink.png), [Paper](pictures/paper.png) | [Ink](pictures/phone-ink.png) |
| Today not started | [Ink](pictures/not-started-ink.png) | [Paper](pictures/not-started-phone-paper.png) |
| New writer | [Ink](pictures/new-writer-ink.png) | [Ink](pictures/new-writer-phone-ink.png) |
| No connections | [Ink](pictures/no-connections-ink.png) | |
| Loading, failed, offline | [loading](pictures/loading-ink.png), [failed](pictures/failed-ink.png), [offline](pictures/offline-ink.png) | |

## Decisions

- **Today first:** the date, the first line if there is one, and "Open today's
  page" or "Start today's page". Looking at Home creates no page.
- **Recent work:** the last edited notes and journal pages, as rows.
- **Unfinished ideas:** each says why it is listed. "Show more" opens the rest.
- **Connections:** the top three from "Me", with the AI mark and both quotes.
  Keep and Reject stay on "Me".
- **Empty sections are hidden,** not shown empty.
- **Wide screens:** two columns. Recent work, with a line of each, is on the
  left. The Inbox, unfinished ideas and connections are on the right.
- **One gold button:** today's page. "New note" is beside it, plain. "Sign out"
  is at the foot of Settings. The pictures here are from before this.
- **Menu:** "Home" first; on a phone, first under More.
