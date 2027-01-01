import { EntryDialog } from "./EntryDialog";
import type { Calendar } from "./useCalendar";
import type { EntryForm } from "./useEntryForm";

/** The form of the entry being added or changed, if one is. */
export function OpenEntry({
  form,
  calendar,
}: {
  form: EntryForm;
  calendar: Calendar;
}) {
  return (
    form.draft && (
      <EntryDialog
        key={form.draft.id}
        draft={form.draft}
        calendar={calendar}
        onClose={form.close}
      />
    )
  );
}
