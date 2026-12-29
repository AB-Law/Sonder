import { useState } from "react";

import type {
  SharedNote,
  SharedReason,
  SplitChoice,
} from "../../../api/client";
import { CONTROL } from "../../../shared/controlStyles";
import { FormDialog } from "../../../shared/FormDialog";
import { keepSeparate } from "./settingsApi";

const REASONS: Record<SharedReason, string> = {
  other_space: "Also in another space",
  journal: "A journal page",
  linked: "Linked to a note outside this space",
};

/** A note that another space uses is usually left to it; others are copied. */
function usual(note: SharedNote): SplitChoice {
  return note.reasons.includes("other_space") ? "take_out" : "copy";
}

interface RowProps {
  note: SharedNote;
  choice: SplitChoice;
  onChoose: (choice: SplitChoice) => void;
}

/** One shared note, why it is shared, and what will happen to it. */
function Row({ note, choice, onChoose }: RowProps) {
  const name = note.name || "Untitled";
  return (
    <li className="grid gap-1.5 border-t border-line py-2 wrap-anywhere">
      <strong className="text-sm">{name}</strong>
      <small className="text-[13px] text-quiet">
        {note.reasons.map((reason) => REASONS[reason]).join(" · ")}
      </small>
      <select
        className={CONTROL}
        aria-label={`What happens to ${name}`}
        value={choice}
        onChange={(event) => {
          onChoose(event.target.value === "copy" ? "copy" : "take_out");
        }}
      >
        <option value="copy">Copy into this space</option>
        <option value="take_out">Take out of this space</option>
      </select>
    </li>
  );
}

interface Props {
  spaceId: string;
  notes: SharedNote[];
  /** The space is now separate. */
  onSplit: () => Promise<void>;
  onClose: () => void;
}

/** Asks what happens to each shared note, then keeps the space separate. */
export function SplitDialog({ spaceId, notes, onSplit, onClose }: Props) {
  const [listed, setListed] = useState(notes);
  const [chosen, setChosen] = useState<Record<string, SplitChoice>>({});
  const choiceFor = (note: SharedNote) => chosen[note.id] ?? usual(note);

  async function split(): Promise<string> {
    const choices = Object.fromEntries(
      listed.map((note) => [note.id, choiceFor(note)]),
    );
    const shared = await keepSeparate(spaceId, choices);
    if (shared === null) {
      return "That was not saved. Try again.";
    }
    if (shared.length > 0) {
      const known = new Set(listed.map((note) => note.id));
      setListed([...listed, ...shared.filter((note) => !known.has(note.id))]);
      return "Nothing has changed yet. More notes need a choice: check the list and try again.";
    }
    await onSplit();
    return "";
  }

  return (
    <FormDialog
      title={`Split ${String(listed.length)} ${listed.length === 1 ? "note" : "notes"} first`}
      note="A copy is a new note that belongs only to this space. The original stays where it is."
      action="Split and keep separate"
      onSave={split}
      onClose={onClose}
    >
      <p className="text-quiet">
        This space shares these with your other notes. Choose what happens to
        each, then it can be kept separate.
      </p>
      <ul className="max-h-[50vh] overflow-y-auto px-1">
        {listed.map((note) => (
          <Row
            key={note.id}
            note={note}
            choice={choiceFor(note)}
            onChoose={(choice) => {
              setChosen((now) => ({ ...now, [note.id]: choice }));
            }}
          />
        ))}
      </ul>
    </FormDialog>
  );
}
