# Daily page and calendar

Today's journal page, the week and month around it, and an optional schedule.
The addresses are `/today`, `/today/2026-12-20`, and `/today/week/...` and
`/today/month/...` with a date.

## The files

- [TodayScreen.tsx](TodayScreen.tsx): picks the day, week or month.
- [DayScreen.tsx](DayScreen.tsx): the journal ([Journal.tsx](Journal.tsx)) and
  the day's [SchedulePanel.tsx](SchedulePanel.tsx).
- [CalendarScreen.tsx](CalendarScreen.tsx): the week and month, with a list of
  days ([WeekList.tsx](WeekList.tsx)) and dots
  ([MonthCompact.tsx](MonthCompact.tsx)) on a phone.
- [CalendarBar.tsx](CalendarBar.tsx): the header, shared by all three.
- [TimeGrid.tsx](TimeGrid.tsx) and [entryTimes.ts](entryTimes.ts): the hours,
  and placing entries that overlap side by side.
- [EntryDialog.tsx](EntryDialog.tsx): adding, changing and deleting an entry.
- [useCalendar.ts](useCalendar.ts): entries, journal lines and the schedule
  switch. [scheduleApi.ts](scheduleApi.ts) has the calls.
- [useDay.ts](useDay.ts): opens the page, with [dayApi.ts](dayApi.ts).
- [useDayKeys.ts](useDayKeys.ts): `[` and `]` move back and on.

## Rules that must stay true

1. A day ahead takes schedule entries, but no journal page is made for it.
2. A page is opened only after the text just left has been sent
   ([pendingSaves.ts](../../shared/pendingSaves.ts)), so coming back to a day
   never shows older text.
3. The editor is handed in ([dayEditor.ts](../../shared/dayEditor.ts)), because
   a screen never imports from another screen.

## Decisions

- The schedule is off until turned on, and then the journal shows as before.
  The choice is kept for the account ([schedule](../../../../server/sonder/schedule/README.md)).
- Opening a day makes its empty page. Only a page with words shows in the week
  and month.
- Below 1100 pixels the journal and the schedule are two tabs.
- Formatting stays closed until asked for, or Escape is pressed in the text.
- The Details panel and the line saying who may read the page come from the
  writing screen, through the same hand-in as the editor.
- Details holds "Delete page" ([deleting](../note/deleting.md)).
- Not built: repeating entries, reminders, importing other calendars.

## Tests

[TodayScreen.test.tsx](TodayScreen.test.tsx) covers the journal page and
[CalendarScreen.test.tsx](CalendarScreen.test.tsx) the calendar.
[today.spec.ts](../../../e2e/today.spec.ts) and
[calendar.spec.ts](../../../e2e/calendar.spec.ts) run both in a browser.
