# The assistant

Part of [Screen designs](../../README.md). **Waiting for approval.** Design for
issue #262; the feature is #31.

## Open it

Run `python3 -m http.server 4173` in `docs/design`, open
<http://127.0.0.1:4173> and choose "Assistant". Ask, the quotes, "Back" and both
choices work.

## Pictures

| State | Computer | Phone |
| --- | --- | --- |
| Before asking | [Ink](pictures/start-ink.png), [Paper](pictures/start-paper.png) | [Ink](pictures/start-phone-ink.png) |
| Answer and follow-up | [Ink](pictures/ink.png), [Paper](pictures/paper.png) | [Ink](pictures/phone-ink.png) |
| Cloud answer, private left out | [cloud](pictures/cloud-ink.png), [left out](pictures/left-out-ink.png) | [left out](pictures/left-out-phone-ink.png) |
| Quoted paragraph opened | [Ink](pictures/opened-ink.png) | [Ink](pictures/opened-phone-ink.png) |
| Another world chosen | [Ink](pictures/new-world-ink.png) | [Ink](pictures/new-world-phone-ink.png) |
| Found nothing, can't answer fully | [nothing](pictures/nothing-ink.png), [can't fully](pictures/partial-ink.png) | [Paper](pictures/partial-phone-paper.png) |
| Working, stopped, failed | [working](pictures/working-ink.png), [stopped](pictures/stopped-ink.png), [failed](pictures/failed-ink.png) | |
| No model, cloud limit reached | [no model](pictures/no-model-ink.png), [limit](pictures/cap-ink.png) | |

## Proposed

- **World:** "Ask about" is always at the top, "Real life" by default, or one
  separate space. Each answer names its world. Changing it starts a new
  conversation.
- **Who answers:** chosen beside the box, with a line saying what leaves this
  computer before you send. Each answer says "This computer" or "Cloud" and the
  company, with its own symbol, so colour is not needed.
- **Quote or AI:** your words are in the writing font, in quotation marks, with
  the note and date. AI's words carry the AI mark.
- **Opening a quote:** the note opens at that paragraph.
- **Private:** a cloud answer says how many private paragraphs it left out.
- **Nothing saved:** the start says so.
- **Menu:** "Assistant" after Search; on a phone, under More.
