/** The "Related notes" part of the Details panel. */
import { AiMark } from "../../shared/AiMark";
import { notePath, openNote } from "../../shared/noteAddress";
import type { ListedRelated } from "../../api/client";
import { AnsweredRow } from "./FoundRows";
import { lookAgain, notRelated, relateAgain, type Related } from "./relatedApi";
import { showParagraph } from "./showParagraph";
import type { Answering } from "./useAnswers";
import { useRelated } from "./useRelated";
import "./found.css";
import "./related.css";

const LOCAL_OFF =
  "Waiting. AI will look for related notes when AI on this computer is running.";

const WORDS: Partial<Record<Related["state"], string>> = {
  waiting:
    "AI has not looked for related notes for the latest words yet. It will, shortly after you stop writing.",
  not_read:
    "AI has not looked for related notes yet. It will after you next change this note.",
  no_ai: "No AI reads this note, so it is not compared with others.",
};

function State({ data }: { data: Related }) {
  if (data.state === "failed") {
    return null;
  }
  const some = data.related.length > 0;
  const empty = some ? "" : "No related notes yet.";
  // Another note's turn may have related them before this one had its own.
  const where = some && data.state === "not_read" ? "" : WORDS[data.state];
  const words = data.localOff ? LOCAL_OFF : (where ?? empty);
  return words ? <p aria-live="polite">{words}</p> : null;
}

/** The other note, opened at the sentence it was related by. */
function Other({ one }: { one: ListedRelated }) {
  const passage = one.there.passage_id;
  return (
    <a
      href={notePath(one.note_id, passage)}
      onClick={(event) => {
        // With a modifier the browser opens it in a new tab, as for any link.
        if (!event.ctrlKey && !event.metaKey && !event.shiftKey) {
          event.preventDefault();
          openNote(one.note_id, passage);
        }
      }}
    >
      {one.name || "Untitled note"}
    </a>
  );
}

function RelatedRow({
  noteId,
  one,
  at,
  onAnswer,
}: {
  noteId: string;
  one: ListedRelated;
  at: number;
  onAnswer: (answering: Answering) => void;
}) {
  const remove = async () =>
    (await notRelated(one))
      ? { words: "Removed.", undo: () => relateAgain(noteId, one) }
      : null;
  return (
    <li>
      <p className="found-what">
        <AiMark /> <Other one={one} />{" "}
        {one.kind_name && <small>{one.kind_name}</small>}
      </p>
      <p className="related-why">{one.reason}</p>
      <dl className="related-quotes">
        <dt>Here</dt>
        <dd>
          <button
            type="button"
            className="found-quote"
            title="Show it in the note"
            onClick={() => {
              showParagraph(one.here.passage_id);
            }}
          >
            “{one.here.quote}”
          </button>
        </dd>
        <dt>There</dt>
        <dd>“{one.there.quote}”</dd>
      </dl>
      {one.level === "local_only" && (
        <p className="related-private">
          Compared on this computer, because one note is private.
        </p>
      )}
      <div className="found-choices">
        <button
          type="button"
          className="note-tool"
          aria-label={`Not related: ${one.name || "Untitled note"}`}
          onClick={() => {
            // Pairs, not links, are rejected, and a link put back has a new ID.
            onAnswer({ key: one.note_id, at, run: remove });
          }}
        >
          Not related
        </button>
      </div>
    </li>
  );
}

function Failed({ noteId, onRead }: { noteId: string; onRead: () => void }) {
  return (
    <div role="alert">
      <p>AI could not look for related notes. Your words are safe.</p>
      <button
        type="button"
        className="note-tool"
        onClick={() => {
          void lookAgain(noteId).then(onRead);
        }}
      >
        Try again
      </button>
    </div>
  );
}

function Listed({ noteId }: { noteId: string }) {
  const { state, retry, reload, answers, answer, undo, failed } =
    useRelated(noteId);
  if (state.kind === "loading") {
    return <p aria-live="polite">Loading related notes…</p>;
  }
  if (state.kind === "failed") {
    return (
      <div role="alert">
        <p>Related notes did not load.</p>
        <button type="button" className="note-tool" onClick={retry}>
          Try again
        </button>
      </div>
    );
  }
  const data = state.value;
  const answered = new Set(answers.map((one) => one.key));
  const rows = data.related
    .filter((one) => !answered.has(one.note_id))
    .map((one, at) => (
      <RelatedRow
        key={one.note_id}
        noteId={noteId}
        one={one}
        at={at}
        onAnswer={answer}
      />
    ));
  for (const one of answers) {
    rows.splice(
      one.at,
      0,
      <AnsweredRow key={`answered:${one.key}`} answer={one} onUndo={undo} />,
    );
  }
  return (
    <>
      {data.state === "failed" && (
        <Failed noteId={noteId} onRead={() => void reload()} />
      )}
      <State data={data} />
      {rows.length > 0 && <ul className="found">{rows}</ul>}
      {failed && <p role="alert">{failed}</p>}
    </>
  );
}

export function RelatedNotes({ noteId }: { noteId: string }) {
  return (
    <>
      <h2>Related notes</h2>
      {/* Answers are about one note, and go when the panel shows another. */}
      <Listed key={noteId} noteId={noteId} />
    </>
  );
}
