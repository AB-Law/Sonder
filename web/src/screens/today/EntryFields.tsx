import type { Draft } from "./useEntryForm";

interface Props {
  draft: Draft;
  /** The look of a field. */
  control: string;
  onChange: (draft: Draft) => void;
}

function Times({ draft, control, onChange }: Props) {
  return (
    <div className="grid grid-cols-2 gap-3">
      <label className="grid gap-1 text-sm font-medium">
        <span>From</span>
        <input
          type="time"
          className={control}
          value={draft.starts}
          onChange={(event) => {
            onChange({ ...draft, starts: event.target.value });
          }}
        />
      </label>
      <label className="grid gap-1 text-sm font-medium">
        <span>To</span>
        <input
          type="time"
          className={control}
          value={draft.ends}
          onChange={(event) => {
            onChange({ ...draft, ends: event.target.value });
          }}
        />
      </label>
    </div>
  );
}

export function EntryFields(props: Props) {
  const { draft, control, onChange } = props;
  return (
    <>
      <label className="grid gap-1 text-sm font-medium">
        <span>Title</span>
        <input
          className={control}
          value={draft.title}
          maxLength={200}
          onChange={(event) => {
            onChange({ ...draft, title: event.target.value });
          }}
        />
      </label>
      <label className="grid gap-1 text-sm font-medium">
        <span>Day</span>
        <input
          type="date"
          className={control}
          value={draft.day}
          onChange={(event) => {
            onChange({ ...draft, day: event.target.value });
          }}
        />
      </label>
      <label className="flex min-h-11 items-center gap-2 text-sm font-medium">
        <input
          type="checkbox"
          checked={draft.allDay}
          onChange={(event) => {
            onChange({ ...draft, allDay: event.target.checked });
          }}
        />
        <span>All day</span>
      </label>
      {!draft.allDay && <Times {...props} />}
    </>
  );
}
