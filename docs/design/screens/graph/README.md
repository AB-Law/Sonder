# The graph screens

Part of [Screen designs](../../README.md). **Waiting for approval.** Design for
issue #238; the feature is #29.

## Open it

Run `python3 -m http.server 47315` in `docs/design`, open
<http://127.0.0.1:47315> and choose "Explore the graph" or "A note's map".

## Pictures

Each is in [pictures](pictures) as `<state>-ink.png` and `<state>-paper.png`,
with `-phone` before the theme for the phone.

| View | Computer | Phone |
| --- | --- | --- |
| One note | [Ink](pictures/item-ink.png), [Paper](pictures/item-paper.png) | [Ink](pictures/item-phone-ink.png) |
| As a list | [Ink](pictures/item-list-ink.png) | [Ink](pictures/item-list-phone-ink.png) |
| Source of your link, AI's link | [yours](pictures/your-link-ink.png), [AI](pictures/ai-link-ink.png) | [AI](pictures/ai-link-phone-ink.png) |
| No sentence, paragraph gone | [made on a map](pictures/no-sentence-ink.png), [gone](pictures/paragraph-gone-ink.png) | [gone](pictures/paragraph-gone-phone-ink.png) |
| Show what AI found, on | [Ink](pictures/ai-found-ink.png), [Paper](pictures/ai-found-paper.png) | [Paper](pictures/ai-found-phone-paper.png) |
| Past 500 | [Ink](pictures/see-more-ink.png) | [Ink](pictures/see-more-phone-ink.png) |
| Search and filters | [filters](pictures/filters-ink.png), [no matches](pictures/no-matches-ink.png) | [filters](pictures/filters-phone-ink.png) |
| A space | [Ink](pictures/space-ink.png), [Paper](pictures/space-paper.png) | [Ink](pictures/space-phone-ink.png) |
| Everything, closed and opened | [groups](pictures/everything-ink.png), [one open](pictures/opened-group-ink.png) | [groups](pictures/everything-phone-ink.png) |
| Empty, loading, failed | [empty](pictures/empty-ink.png), [loading](pictures/loading-ink.png), [failed](pictures/failed-ink.png) | [empty](pictures/empty-phone-ink.png) |
| A note's map | [Ink](pictures/note-map-ink.png), [Paper](pictures/note-map-paper.png) | [Ink](pictures/note-map-phone-ink.png) |
| Map: source, list, limit | [source](pictures/note-source-ink.png), [list](pictures/note-list-ink.png), [limit](pictures/note-limit-ink.png) | [source](pictures/note-source-phone-ink.png) |

## Proposed

- **Types:** a mark with one to three letters that no other type has, in one of
  six shapes. The letters tell types apart; shapes repeat. The key and the list
  write the type out. A note with no type has a plain circle.
- **Links:** solid with a word for yours; dashed, starting "AI", for AI's. The
  arrow points the way it reads. Choosing one shows its sentence.
- **Crowded graphs:** names and words show for the nearest, the rest on zoom or
  when chosen. Lines stay solid or dashed. On a phone, only the middle note's
  links have words. The list always has all of them.
- **What AI found:** off whenever a graph opens. Hollow dashed mark, slanted
  name, "AI" tag, joined by "mentioned in".
- **Past 500:** "Show the next 500" swaps them, so no more are ever drawn.
- **Everything:** each group is named after its most linked note. A separate
  space is its own group, with a double ring. Group lines only count links.
- **Note's map:** at most 50 boxes; the list has all. Drag and Connect stay.
- **Keys:** arrows move between dots, + and -, 0 fits, L lists.
