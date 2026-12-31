/** "Possible contradiction" above the text, with both quotes. */
import type { ShownContradiction } from "../../api/client";
import { AiMark } from "../../shared/AiMark";
import { notePath, openNote } from "../../shared/noteAddress";
import { saveStatus } from "../../shared/noteStatus";
import { announceSpacesChanged } from "../../shared/spacesChanged";
import { dismiss, takeBack } from "./contradictionApi";
import { AnsweredRow } from "./FoundRows";
import { showParagraph } from "./showParagraph";
import type { Answering } from "./useAnswers";
import { useContradictions } from "./useContradictions";
import "./found.css";
import "./contradictions.css";

/** The line in the other note. Pressing it opens its paragraph. */
function TheirLine({ found }: Readonly<{ found: ShownContradiction }>) {
  const { note_id: note, passage_id: passage, quote } = found.there;
  const name = found.other_name || "Untitled note";
  return (
    <figure>
      <blockquote>“{quote}”</blockquote>
      <figcaption>
        <a
          href={notePath(note, passage)}
          onClick={(event) => {
            // With a modifier the browser opens it in a new tab.
            if (!event.ctrlKey && !event.metaKey && !event.shiftKey) {
              event.preventDefault();
              openNote(note, passage);
            }
          }}
        >
          {name}
        </a>{" "}
        · Canon
      </figcaption>
    </figure>
  );
}

function OurLine({ found }: Readonly<{ found: ShownContradiction }>) {
  return (
    <figure>
      <blockquote>
        <button
          type="button"
          className="found-quote"
          title="Show it in the note"
          onClick={() => {
            showParagraph(found.here.passage_id);
          }}
        >
          “{found.here.quote}”
        </button>
      </blockquote>
      <figcaption>This note · Canon</figcaption>
    </figure>
  );
}

/** Sets the note's status in each space, then has the status row read again. */
async function setIn(
  spaces: readonly string[],
  noteId: string,
  status: "draft" | "canon",
): Promise<boolean> {
  const saved = await Promise.all(
    spaces.map((space) => saveStatus(space, noteId, status)),
  );
  announceSpacesChanged();
  return saved.every(Boolean);
}

interface CardProps {
  noteId: string;
  found: ShownContradiction;
  at: number;
  onAnswer: (answering: Answering) => void;
}

function Card({ noteId, found, at, onAnswer }: Readonly<CardProps>) {
  const id = found.contradiction_id;
  const name = `clash-${id}`;
  const dismissed = async () =>
    (await dismiss(id))
      ? {
          words: "Dismissed. Sonder will not ask about these two lines again.",
          undo: () => takeBack(id),
        }
      : null;
  const drafted = async () =>
    (await setIn(found.space_ids, noteId, "draft"))
      ? {
          words: "This note is now a draft.",
          undo: () => setIn(found.space_ids, noteId, "canon"),
        }
      : null;
  return (
    <aside className="clash" aria-labelledby={name}>
      <h2 id={name}>Possible contradiction</h2>
      <p>
        <AiMark /> {found.reason} Sonder may be wrong.
      </p>
      <TheirLine found={found} />
      <OurLine found={found} />
      <div className="found-choices">
        <button
          type="button"
          className="note-tool"
          onClick={() => {
            onAnswer({ key: id, at, run: dismissed });
          }}
        >
          Not a contradiction
        </button>
        <button
          type="button"
          className="note-tool"
          onClick={() => {
            onAnswer({ key: `draft:${id}`, at, run: drafted });
          }}
        >
          Make this note a draft
        </button>
      </div>
    </aside>
  );
}

function Listed({ noteId }: Readonly<{ noteId: string }>) {
  const { state, answers, answer, undo, failed } = useContradictions(noteId);
  // Most notes have none, so nothing shows while loading or if it fails.
  const found = state.kind === "ready" ? state.value : [];
  // Either answer takes the card away until it is undone.
  const answered = new Set(answers.map((one) => one.key.replace("draft:", "")));
  const open = found.filter((one) => !answered.has(one.contradiction_id));
  if (open.length === 0 && answers.length === 0) {
    return null;
  }
  return (
    <div className="note-column contradictions">
      {open.map((one, at) => (
        <Card
          key={one.contradiction_id}
          noteId={noteId}
          found={one}
          at={at}
          onAnswer={answer}
        />
      ))}
      {answers.length > 0 && (
        <ul className="found">
          {answers.map((one) => (
            <AnsweredRow key={one.key} answer={one} onUndo={undo} />
          ))}
        </ul>
      )}
      {failed && <p role="alert">{failed}</p>}
    </div>
  );
}

export function Contradictions({ noteId }: Readonly<{ noteId: string }>) {
  // Answers are about one note, and go when another is shown.
  return <Listed key={noteId} noteId={noteId} />;
}
