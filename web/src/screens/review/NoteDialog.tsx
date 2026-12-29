/** Edit, for a match with a note: pick the note that is really meant. */
import { useEffect, useState } from "react";

import { CONTROL } from "../../shared/controlStyles";
import { FormDialog } from "../../shared/FormDialog";
import { notesLike, type NoteChoice, type Waiting } from "./reviewApi";
import { worldName } from "./words";

interface Props {
  card: Waiting;
  onChoose: (noteId: string) => Promise<void>;
  onClose: () => void;
}

/** The note asked about comes first, so that it starts chosen. */
function useChoices(card: Waiting, words: string): NoteChoice[] {
  const { note_id: from } = card.first;
  const { note_id: asked, name } = card.second;
  const [found, setFound] = useState<NoteChoice[]>([]);

  useEffect(() => {
    let wanted = true;
    void notesLike(words, from).then((notes) => {
      if (wanted && notes) {
        setFound(notes);
      }
    });
    return () => {
      wanted = false;
    };
  }, [words, from]);

  const first = { id: asked, name: name || "Untitled note" };
  return words === name
    ? [first, ...found.filter((note) => note.id !== asked)]
    : found;
}

export function NoteDialog({ card, onChoose, onClose }: Props) {
  const [words, setWords] = useState(card.second.name);
  const [picked, setPicked] = useState("");
  const choices = useChoices(card, words);
  const chosen = choices.find((note) => note.id === picked) ?? choices[0];

  return (
    <FormDialog
      title="Which note is it?"
      note={`Only notes from ${worldName(card.world_name)} are listed.`}
      action="Link this one"
      onClose={onClose}
      onSave={async () => {
        if (!chosen) {
          return "Choose a note first.";
        }
        await onChoose(chosen.id);
        return "";
      }}
    >
      <label className="grid gap-1.5 text-sm font-medium">
        Find a note
        <input
          type="search"
          className={CONTROL}
          value={words}
          onChange={(event) => {
            setWords(event.target.value);
          }}
        />
      </label>
      <label className="grid gap-1.5 text-sm font-medium">
        Note
        <select
          className={CONTROL}
          value={chosen?.id ?? ""}
          onChange={(event) => {
            setPicked(event.target.value);
          }}
        >
          {choices.map((note) => (
            <option key={note.id} value={note.id}>
              {note.name}
            </option>
          ))}
        </select>
      </label>
    </FormDialog>
  );
}
