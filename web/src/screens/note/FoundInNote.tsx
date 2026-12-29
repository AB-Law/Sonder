/** The "Found in this note" part of the Details panel. */
import type { ReactElement } from "react";

import type { NoteFound } from "../../api/client";
import { readAgain } from "./foundApi";
import { AnsweredRow, ItemRow, LinkRow, QuestionRow } from "./FoundRows";
import { useFound, type Found } from "./useFound";
import "./found.css";

const WORDS: Partial<Record<NoteFound["state"], string>> = {
  waiting:
    "AI has not read the latest words yet. It will, shortly after you stop writing, when its model is available.",
  not_read: "AI has not read this note yet. It will after you next change it.",
  no_ai: "No AI reads this note, so nothing is found.",
};

function State({ found }: { found: NoteFound }) {
  if (found.state === "failed") {
    return null;
  }
  const empty = [found.links, found.items, found.questions ?? []].every(
    (list) => list.length === 0,
  );
  const words =
    WORDS[found.state] ?? (empty ? "Nothing to link in this note." : "");
  return words ? <p aria-live="polite">{words}</p> : null;
}

function Failed({ noteId, onRead }: { noteId: string; onRead: () => void }) {
  return (
    <div role="alert">
      <p>AI could not read this note. Your words are safe.</p>
      <button
        type="button"
        className="note-tool"
        onClick={() => {
          void readAgain(noteId).then(onRead);
        }}
      >
        Try again
      </button>
    </div>
  );
}

/** What was found, with each answered row where it was. */
function rows(noteId: string, data: NoteFound, found: Found) {
  const { answers, answer, undo } = found;
  const answered = new Set(answers.map((one) => one.key));
  // The link a yes made has the question's ID. Its answer stands for it.
  for (const { key } of answers) {
    if (key.startsWith("question:")) {
      answered.add(key.replace("question:", "link:"));
    }
  }
  const listed: ReactElement[] = [
    ...data.links
      .map((link) => ({ key: `link:${link.link_id}`, link }))
      .filter(({ key }) => !answered.has(key))
      .map(({ key, link }, at) => (
        <LinkRow
          key={key}
          noteId={noteId}
          at={at}
          onAnswer={answer}
          link={link}
        />
      )),
  ];
  const questions = (data.questions ?? []).filter(
    (one) => !answered.has(`question:${one.suggestion_id}`),
  );
  for (const question of questions) {
    listed.push(
      <QuestionRow
        key={`question:${question.suggestion_id}`}
        at={listed.length}
        onAnswer={answer}
        question={question}
      />,
    );
  }
  const items = data.items.filter(
    (item) => !answered.has(`item:${item.entity_id}`),
  );
  for (const item of items) {
    listed.push(
      <ItemRow
        key={`item:${item.entity_id}`}
        noteId={noteId}
        at={listed.length}
        onAnswer={answer}
        item={item}
      />,
    );
  }
  for (const one of answers) {
    listed.splice(
      one.at,
      0,
      <AnsweredRow key={`answered:${one.key}`} answer={one} onUndo={undo} />,
    );
  }
  return listed;
}

function Ready({
  noteId,
  data,
  found,
}: {
  noteId: string;
  data: NoteFound;
  found: Found;
}) {
  const listed = rows(noteId, data, found);
  return (
    <>
      {data.state === "failed" && (
        <Failed noteId={noteId} onRead={() => void found.reload()} />
      )}
      <State found={data} />
      {listed.length > 0 && <ul className="found">{listed}</ul>}
      {found.failed && <p role="alert">{found.failed}</p>}
    </>
  );
}

function Listed({ noteId }: { noteId: string }) {
  const found = useFound(noteId);
  const { state, retry } = found;
  if (state.kind === "loading") {
    return <p aria-live="polite">Loading what AI found…</p>;
  }
  if (state.kind === "failed") {
    return (
      <div role="alert">
        <p>What AI found did not load.</p>
        <button type="button" className="note-tool" onClick={retry}>
          Try again
        </button>
      </div>
    );
  }
  return <Ready noteId={noteId} data={state.value} found={found} />;
}

export function FoundInNote({ noteId }: { noteId: string }) {
  return (
    <>
      <h2>Found in this note</h2>
      {/* Answers are about one note, and go when the panel shows another. */}
      <Listed key={noteId} noteId={noteId} />
    </>
  );
}
