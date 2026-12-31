import { useRef, useState, type KeyboardEvent, type Ref } from "react";

import { notesAddress } from "../../shared/libraryAddress";
import { useNoteGroups, type NoteGroups } from "./useNoteGroups";
import type { Group, GroupKind } from "../../shared/groupApi";
import "./labels.css";

/** "#water" is a label. Other words are a topic, which is a collection. */
function read(words: string): { kind: GroupKind; name: string } {
  const text = words.trim();
  return text.startsWith("#")
    ? { kind: "tags", name: text.slice(1).trim() }
    : { kind: "collections", name: text };
}

interface ChipsProps {
  groups: NoteGroups;
  onRemove: (kind: GroupKind, group: Group) => void;
}

function Chips({ groups, onRemove }: ChipsProps) {
  return (
    <>
      {groups.collections.map((topic) => (
        <span key={topic.id} className="label-topic">
          <a href={notesAddress({ collection: topic.id, label: null })}>
            {topic.name}
          </a>
          <button
            type="button"
            aria-label={`Remove topic ${topic.name}`}
            onClick={() => {
              onRemove("collections", topic);
            }}
          >
            ×
          </button>
        </span>
      ))}
      {groups.tags.map((tag) => (
        <button
          key={tag.id}
          type="button"
          className="label-tag"
          aria-label={`Remove label ${tag.name}`}
          onClick={() => {
            onRemove("tags", tag);
          }}
        >
          #{tag.name} ×
        </button>
      ))}
    </>
  );
}

type Add = (kind: GroupKind, name: string) => Promise<boolean>;

/** Enter adds what is typed. It is kept if that did not work. */
function NewLabel({ onAdd, ref }: { onAdd: Add; ref: Ref<HTMLInputElement> }) {
  const [words, setWords] = useState("");

  async function addTyped(event: KeyboardEvent<HTMLInputElement>) {
    const { kind, name } = read(words);
    if (event.key !== "Enter" || event.nativeEvent.isComposing || !name) {
      return;
    }
    event.preventDefault();
    if (await onAdd(kind, name)) {
      setWords("");
    }
  }

  return (
    <input
      ref={ref}
      aria-label="Add a topic, or a label starting with #"
      placeholder="Topic or #label"
      maxLength={101}
      value={words}
      onChange={(event) => {
        setWords(event.target.value);
      }}
      onKeyDown={(event) => void addTyped(event)}
    />
  );
}

/** The topics and #labels above the note's title. */
export function NoteLabels({ noteId }: { noteId: string }) {
  const { state, retry, problem, add, remove } = useNoteGroups(noteId);
  const input = useRef<HTMLInputElement>(null);

  if (state.kind === "loading") {
    return (
      <p className="note-column labels labels-quiet" aria-live="polite">
        Loading topics and labels…
      </p>
    );
  }
  if (state.kind === "failed") {
    return (
      <p className="note-column labels" role="alert">
        Topics and labels did not load.{" "}
        <button type="button" className="label-tag" onClick={retry}>
          Try again
        </button>
      </p>
    );
  }
  return (
    <div className="note-column labels">
      <Chips
        groups={state.value}
        onRemove={(kind, group) => {
          // The button pressed is about to go, so keep the focus close by.
          input.current?.focus();
          void remove(kind, group);
        }}
      />
      <NewLabel ref={input} onAdd={add} />
      {problem && (
        <p role="alert" className="labels-problem">
          {problem}
        </p>
      )}
    </div>
  );
}
