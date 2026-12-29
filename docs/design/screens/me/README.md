# The Me page

Part of [Screen designs](../../README.md). **Waiting for approval.** Design for
issue #195; the feature is #194.

## Open it

Run `python3 -m http.server 47315` in `docs/design` and open
<http://127.0.0.1:47315/screens/me/me.html>. Keep, Reject, Undo, New and Kept
work.

## Pictures

| State | Computer | Phone |
| --- | --- | --- |
| Connections, Ink | [picture](pictures/ink.png) | [picture](pictures/phone-ink.png) |
| Connections, Paper | [picture](pictures/paper.png) | [picture](pictures/phone-paper.png) |
| Nothing found yet | [Ink](pictures/empty-ink.png), [Paper](pictures/empty-paper.png) | [picture](pictures/empty-phone.png) |
| Working | [Ink](pictures/working-ink.png), [Paper](pictures/working-paper.png) | [picture](pictures/working-phone.png) |
| AI on this computer off | [Ink](pictures/local-off-ink.png), [Paper](pictures/local-off-paper.png) | [picture](pictures/local-off-phone.png) |

## Decisions

- **Where:** "Me" is the first tab in the Library, before Notes and Types. The
  Library still opens on Notes.
- **A connection:** one line saying why, a quote and a link for two or more
  notes, then Keep and Reject. Newest first. It carries the AI mark.
- **Only your words:** the line says what the notes share. It never says how you
  feel or what you are like.
- **Keep:** moves it to "Kept". Your notes are not changed.
- **Reject:** it does not come back. Keep and Reject can both be undone.
- **Private notes:** journal and Inbox are included, compared on this computer
  only. The card says so.
- **AI on this computer off:** the page says private notes are not included.
  New connections use only notes that cloud AI may read. Kept ones stay.
- **Left out:** notes marked "No AI" and spaces kept as a separate world. The
  foot of the page says so.
- **No AI at all, loading and failed** follow the other AI screens.
