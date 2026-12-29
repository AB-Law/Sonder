/** The "Space" part of the Details panel. */
import { useRef, useState } from "react";

import { FormDialog } from "../../shared/FormDialog";
import { spaceChoiceName, type Space } from "../../shared/spaceApi";
import { SpaceSuggestion } from "../../shared/SpaceSuggestion";
import { SPACES_ADDRESS } from "../../shared/spacesAddress";
import { useNoteSpaces, type NoteSpacesState } from "./useNoteSpaces";

interface AdderProps {
  choices: Space[];
  onAdd: (space: Space) => void;
}

/** A button adds, so that stepping through the list by keyboard does not. */
function Adder({ choices, onAdd }: AdderProps) {
  const [chosen, setChosen] = useState("");
  const space = choices.find((each) => each.id === chosen);
  return (
    <>
      <label className="details-field">
        Add to a space
        <select
          value={chosen}
          onChange={(event) => {
            setChosen(event.target.value);
          }}
        >
          <option value="">Choose…</option>
          {choices.map((each) => (
            <option key={each.id} value={each.id}>
              {spaceChoiceName(each)}
            </option>
          ))}
        </select>
      </label>
      {space && (
        <button
          type="button"
          className="note-tool"
          onClick={() => {
            setChosen("");
            onAdd(space);
          }}
        >
          Add
        </button>
      )}
    </>
  );
}

interface MembershipProps extends NoteSpacesState {
  onAdd: (space: Space) => void;
  onRemove: (space: Space) => void;
}

function Membership({ all, joined, onAdd, onRemove }: MembershipProps) {
  const separate = joined.some((space) => space.kept_separate);
  const ids = new Set(joined.map((space) => space.id));
  const choices = all.filter((space) => !ids.has(space.id));
  return (
    <>
      {joined.length === 0 ? (
        <p>Not in a space.</p>
      ) : (
        <ul className="space-chips" aria-label="Spaces this note is in">
          {joined.map((space) => (
            <li key={space.id}>
              <button
                type="button"
                aria-label={`Remove from ${space.name}`}
                onClick={() => {
                  onRemove(space);
                }}
              >
                {space.name} ×
              </button>
            </li>
          ))}
        </ul>
      )}
      {separate && (
        <p>
          This space is kept separate, so the note belongs only here. Remove it
          to add it to another.
        </p>
      )}
      {!separate && choices.length > 0 && (
        <Adder choices={choices} onAdd={onAdd} />
      )}
      {all.length === 0 && <a href={SPACES_ADDRESS}>Make your first space</a>}
    </>
  );
}

interface MoveProps {
  to: Space;
  from: Space[];
  onMove: () => Promise<string>;
  onClose: () => void;
}

function MoveDialog({ to, from, onMove, onClose }: MoveProps) {
  const names = from.map((space) => space.name).join(" and ");
  return (
    <FormDialog
      title={`Move to ${to.name}?`}
      note={`${to.name} is kept separate. This note will leave ${names} and belong only there.`}
      action="Move note"
      onSave={onMove}
      onClose={onClose}
    >
      {null}
    </FormDialog>
  );
}

/** What shows until the spaces are read. */
function Unread({ kind, onRetry }: { kind: string; onRetry: () => void }) {
  if (kind === "loading") {
    return <p aria-live="polite">Loading spaces…</p>;
  }
  if (kind !== "failed") {
    return null;
  }
  return (
    <div role="alert">
      <p>Spaces did not load.</p>
      <button type="button" className="note-tool" onClick={onRetry}>
        Try again
      </button>
    </div>
  );
}

interface SuggestedProps extends NoteSpacesState {
  noteId: string;
  onAdd: (space: Space) => void;
  onGone: () => void;
}

/** Only while the note is in no space. */
function Suggested({ noteId, all, joined, onAdd, onGone }: SuggestedProps) {
  if (joined.length > 0) {
    return null;
  }
  return (
    <SpaceSuggestion
      noteId={noteId}
      buttonClass="note-tool"
      onAccept={(id) => {
        const space = all.find((each) => each.id === id);
        if (space) {
          onAdd(space);
        }
      }}
      onGone={onGone}
    />
  );
}

export function NoteSpaces({ noteId }: { noteId: string }) {
  const { state, retry, message, add, move, remove } = useNoteSpaces(noteId);
  const [moving, setMoving] = useState<Space | null>(null);
  const heading = useRef<HTMLHeadingElement>(null);
  const joined = state.kind === "ready" ? state.value.joined : [];

  // The control pressed is about to go, so the focus stays in this part.
  const keepFocus = () => heading.current?.focus();

  function choose(space: Space) {
    keepFocus();
    if (space.kept_separate && joined.length > 0) {
      setMoving(space);
    } else {
      void add(space);
    }
  }

  return (
    <section className="note-spaces" aria-labelledby="note-spaces-name">
      <h3 id="note-spaces-name" ref={heading} tabIndex={-1}>
        Space
      </h3>
      <Unread kind={state.kind} onRetry={retry} />
      {state.kind === "ready" && (
        <Membership
          {...state.value}
          onAdd={choose}
          onRemove={(space) => {
            keepFocus();
            void remove(space);
          }}
        />
      )}
      {state.kind === "ready" && (
        <Suggested
          noteId={noteId}
          {...state.value}
          onAdd={choose}
          onGone={keepFocus}
        />
      )}
      <p aria-live="polite" className={message.failed ? "details-failed" : ""}>
        {message.words}
      </p>
      {moving && (
        <MoveDialog
          to={moving}
          from={joined}
          onMove={() => move(moving)}
          onClose={() => {
            setMoving(null);
            keepFocus();
          }}
        />
      )}
    </section>
  );
}
