/** The fields of the event form. */
import type { SpaceNote, TimelineEvent } from "../../../api/client";
import { CONTROL } from "../../../shared/controlStyles";
import type { Draft } from "./eventForm";

const LABEL = "grid gap-1.5 text-sm font-semibold";

interface Props {
  draft: Draft;
  onChange: (change: Partial<Draft>) => void;
  /** The events it can be placed by. */
  others: TimelineEvent[];
  notes: SpaceNote[];
}

function Kind({ draft, onChange }: Pick<Props, "draft" | "onChange">) {
  const kinds = [
    { kind: "date", words: "A date" },
    { kind: "place", words: "Before or after another event" },
  ] as const;
  return (
    <fieldset>
      <legend className="text-sm text-quiet">When</legend>
      {kinds.map(({ kind, words }) => (
        <label key={kind} className="flex min-h-11 items-center gap-2">
          <input
            type="radio"
            name="kind"
            checked={draft.kind === kind}
            onChange={() => {
              onChange({ kind });
            }}
          />
          {words}
        </label>
      ))}
    </fieldset>
  );
}

function Place({ draft, onChange, others }: Omit<Props, "notes">) {
  return (
    <>
      <div className="grid grid-cols-[1fr_2fr] gap-2">
        <label className={LABEL}>
          Place it
          <select
            className={CONTROL}
            value={draft.side}
            onChange={(event) => {
              const before = event.target.value === "before";
              onChange({ side: before ? "before" : "after" });
            }}
          >
            <option value="after">After</option>
            <option value="before">Before</option>
          </select>
        </label>
        <label className={LABEL}>
          Event
          <select
            className={CONTROL}
            value={draft.anchorId}
            onChange={(event) => {
              onChange({ anchorId: event.target.value });
            }}
          >
            {others.map((other) => (
              <option key={other.id} value={other.id}>
                {other.name}
              </option>
            ))}
          </select>
        </label>
      </div>
      <label className={LABEL}>
        How you say it (optional)
        <input
          className={CONTROL}
          maxLength={100}
          placeholder="the winter after the coup"
          value={draft.words}
          onChange={(event) => {
            onChange({ words: event.target.value });
          }}
        />
      </label>
    </>
  );
}

export function EventFields(props: Props) {
  const { draft, onChange, notes } = props;
  const gone = draft.noteId && !notes.some((note) => note.id === draft.noteId);
  return (
    <>
      <label className={LABEL}>
        Name
        <input
          className={CONTROL}
          maxLength={100}
          value={draft.name}
          onChange={(event) => {
            onChange({ name: event.target.value });
          }}
        />
      </label>
      <Kind draft={draft} onChange={onChange} />
      {draft.kind === "date" ? (
        <label className={LABEL}>
          Date
          <input
            className={CONTROL}
            placeholder="14 October 1912, or just 1912"
            value={draft.date}
            onChange={(event) => {
              onChange({ date: event.target.value });
            }}
          />
        </label>
      ) : (
        <Place {...props} />
      )}
      <label className={LABEL}>
        Note (optional)
        <select
          className={CONTROL}
          value={draft.noteId}
          onChange={(event) => {
            onChange({ noteId: event.target.value });
          }}
        >
          <option value="">None</option>
          {gone && (
            <option value={draft.noteId}>A note no longer in this space</option>
          )}
          {notes.map((note) => (
            <option key={note.id} value={note.id}>
              {note.name || "Untitled"}
            </option>
          ))}
        </select>
      </label>
    </>
  );
}
