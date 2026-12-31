# Your views over time

Part of [Screen designs](../../README.md). **Waiting for approval.** Design for
issue #272; the feature is #30.

## Open it

Run `python3 -m http.server 47315` in `docs/design`, open
<http://127.0.0.1:47315> and choose "Your views over time". "Not my view" and
Undo work. The switch is under "AI settings".

## Pictures

| State | Computer | Phone |
| --- | --- | --- |
| Views, two of them opposite | [Ink](pictures/ink.png), [Paper](pictures/paper.png) | [Ink](pictures/phone-ink.png), [Paper](pictures/phone-paper.png) |
| One view | [Ink](pictures/one-ink.png), [Paper](pictures/one-paper.png) | [Ink](pictures/one-phone-ink.png), [Paper](pictures/one-phone-paper.png) |
| No views (empty) | [Ink](pictures/empty-ink.png), [Paper](pictures/empty-paper.png) | [Ink](pictures/empty-phone-ink.png), [Paper](pictures/empty-phone-paper.png) |
| After “Not my view” | [Ink](pictures/rejected-ink.png), [Paper](pictures/rejected-paper.png) | [Ink](pictures/rejected-phone-ink.png), [Paper](pictures/rejected-phone-paper.png) |
| Failed to load | [Ink](pictures/failed-ink.png), [Paper](pictures/failed-paper.png) | [Ink](pictures/failed-phone-ink.png), [Paper](pictures/failed-phone-paper.png) |
| Settings: on | [Ink](pictures/settings-ink.png), [Paper](pictures/settings-paper.png) | [Ink](pictures/settings-phone-ink.png), [Paper](pictures/settings-phone-paper.png) |
| Settings: off | [Ink](pictures/settings-off-ink.png), [Paper](pictures/settings-off-paper.png) | [Ink](pictures/settings-off-phone-ink.png), [Paper](pictures/settings-off-phone-paper.png) |

## Decisions

- **Where:** in Details on the topic's note, under "Who may read it" and the
  note's type, above what AI found. Your own text is left as it is.
- **Each view:** the date, your exact words, where they are from, "Not my view"
  and the AI mark. Pressing the words opens that paragraph.
- **No winner:** oldest first, and every view looks the same. Nothing says that
  you changed your mind, contradicted yourself or were wrong. No newest badge.
- **Date:** the journal page's day, otherwise when the words were first saved.
- **Not my view:** it goes, does not come back, and can be undone while the
  panel is open.
- **Empty:** a topic with no views shows nothing at all, not an empty section.
- **Loading:** nothing until the views arrive, so other notes never flicker.
- **The topic note's own level:** views from other notes still show on a note
  marked "No AI". Its own words are not read.
- **Left out:** stories and other separate worlds, so a character's opinion is
  never shown as yours.
- **Switch:** "Find my views", on to begin with, saved at once. Off stops new
  views; found ones stay. It is shown without a cloud key too.
- **Cost:** shown on its own line, and also counted in the monthly limit.

## What building this touches

#273: `extraction`, `graph`, `library`, `api` and AI settings. #274: `graph`,
`api`, `evals`. #275: the note screen. `extraction` and `graph` are also used by
AI reading and the graph view, so take those one at a time.
