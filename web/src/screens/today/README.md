# Daily page

Today's journal page, and moving to other days. It follows the
[daily page design](../../../../docs/design/screens/today/today.html), with only
what works today. Its addresses are `/today` and `/today/2026-12-20`.

## The files

- [TodayScreen.tsx](TodayScreen.tsx): the screen and its parts together.
- [DayHeader.tsx](DayHeader.tsx): previous, next, the calendar, formatting.
- [DayPicker.tsx](DayPicker.tsx) and [Month.tsx](Month.tsx): the calendar.
- [Week.tsx](Week.tsx) and [DayButton.tsx](DayButton.tsx): the days and their
  dots.
- [DayBody.tsx](DayBody.tsx): loading, failed and no time zone.
- [useDay.ts](useDay.ts): opens the page. [useWritten.ts](useWritten.ts): which
  days have writing.
- [useDayKeys.ts](useDayKeys.ts): `[` and `]`.
- [dates.ts](../../shared/dates.ts): sums with calendar days.
- [dayApi.ts](dayApi.ts): the daily page calls, as named outcomes.

## Rules that must stay true

1. A day ahead cannot be opened from the screen.
2. A page is opened only after the text just left has been sent
   ([pendingSaves.ts](../../shared/pendingSaves.ts)), so coming back to a day
   never shows older text.
3. The editor is handed in ([dayEditor.ts](../../shared/dayEditor.ts)), because
   a screen never imports from another screen.

## Decisions

- Opening a day makes its empty page. A dot shows only for a page with words.
- The header stays in place while the page changes, so keyboard focus stays on
  the button pressed.
- Formatting stays closed until asked for, or Escape is pressed in the text.
- The Details panel and the line saying who may read the page come from the
  writing screen, through the same hand-in as the editor.
- Details holds "Delete page" ([deleting](../note/deleting.md)).
- Still to come from the design: the side menu.

## Tests

[TodayScreen.test.tsx](TodayScreen.test.tsx) covers loading, empty and error
states, moving between days, the dots and the keyboard.
[today.spec.ts](../../../e2e/today.spec.ts) checks that a past day keeps its
text.
