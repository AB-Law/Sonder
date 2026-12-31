/** "Your views over time" in the Details panel: your words on this topic. */
import { useRef, type MouseEvent, type ReactNode } from "react";

import type { DatedView } from "../../api/client";
import { AiMark } from "../../shared/AiMark";
import { format } from "../../shared/dates";
import { notePath, openNote } from "../../shared/noteAddress";
import { AnsweredRow } from "./FoundRows";
import { showParagraph } from "./showParagraph";
import { rejectView, takeBackView } from "./topicViewApi";
import type { Answer, Answering } from "./useAnswers";
import { useTopicViews } from "./useTopicViews";
import "./found.css";
import "./topicViews.css";

function dateOf(view: DatedView): string {
  return format(view.day, { day: "numeric", month: "long", year: "numeric" });
}

/** Your words. Pressing them opens the paragraph they are in. */
function Quote({
  noteId,
  view,
}: Readonly<{ noteId: string; view: DatedView }>) {
  const words = `“${view.quote}”`;
  if (view.note_id === noteId) {
    return (
      <button
        type="button"
        className="found-quote view-quote"
        title="Show it in the note"
        onClick={() => {
          showParagraph(view.passage_id);
        }}
      >
        {words}
      </button>
    );
  }
  const open = (event: MouseEvent) => {
    // With a modifier the browser opens it in a new tab, as for any link.
    if (!event.ctrlKey && !event.metaKey && !event.shiftKey) {
      event.preventDefault();
      openNote(view.note_id, view.passage_id);
    }
  };
  return (
    <a
      className="found-quote view-quote"
      title="Open it where you wrote it"
      href={notePath(view.note_id, view.passage_id)}
      onClick={open}
    >
      {words}
    </a>
  );
}

function source(noteId: string, view: DatedView): string {
  if (view.note_id === noteId) {
    return "This note";
  }
  return view.journal ? "Journal" : view.note_name || "Untitled note";
}

interface RowProps {
  noteId: string;
  view: DatedView;
  /** Its place in the list, answers included. */
  at: number;
  onAnswer: (answering: Answering) => void;
  /** Set on the button that gets the focus back after an undo. */
  focus: ((button: HTMLButtonElement | null) => void) | undefined;
}

function ViewRow({ noteId, view, at, onAnswer, focus }: Readonly<RowProps>) {
  const reject = async () =>
    (await rejectView(view.view_id))
      ? {
          words: "Removed. It will not come back.",
          undo: () => takeBackView(view.view_id),
        }
      : null;
  return (
    <li>
      <p className="view-what">
        <AiMark /> <time dateTime={view.day}>{dateOf(view)}</time>
      </p>
      <Quote noteId={noteId} view={view} />
      <p className="view-from" id={`view-from-${view.view_id}`}>
        {source(noteId, view)}
      </p>
      <div className="found-choices">
        <button
          type="button"
          className="note-tool"
          ref={focus}
          aria-label={`Not my view: the one from ${dateOf(view)}`}
          // Two views can share a date, so say where this one is from too.
          aria-describedby={`view-from-${view.view_id}`}
          onClick={() => {
            onAnswer({ key: view.view_id, at, run: reject });
          }}
        >
          Not my view
        </button>
      </div>
    </li>
  );
}

/** Which button to focus once an undone view is back. */
function useReturningFocus(undo: (answer: Answer) => void) {
  const returning = useRef<string | null>(null);
  const takeFocus = (button: HTMLButtonElement | null) => {
    // Not if you have moved on while the undo was on its way.
    if (button && document.activeElement === document.body) {
      returning.current = null;
      button.focus();
    }
  };
  return {
    focusFor: (viewId: string) =>
      returning.current === viewId ? takeFocus : undefined,
    onUndo: (answer: Answer) => {
      returning.current = answer.key;
      undo(answer);
    },
  };
}

function Section({ children }: Readonly<{ children: ReactNode }>) {
  return (
    <section className="topic-views" aria-labelledby="topic-views-name">
      <h2 id="topic-views-name">Your views over time</h2>
      {children}
    </section>
  );
}

function Listed({ noteId }: Readonly<{ noteId: string }>) {
  const { state, retry, answers, answer, undo, failed } = useTopicViews(noteId);
  const { focusFor, onUndo } = useReturningFocus(undo);
  // Nothing while loading, so that other notes never flicker.
  if (state.kind === "loading") {
    return null;
  }
  if (state.kind === "failed") {
    return (
      <Section>
        <div role="alert">
          <p>Your views did not load.</p>
          <button type="button" className="note-tool" onClick={retry}>
            Try again
          </button>
        </div>
      </Section>
    );
  }
  const answered = new Map(answers.map((one) => [one.key, one]));
  const left = state.value.filter((view) => !answered.has(view.view_id));
  // An answer stays where its view was.
  const entries: (DatedView | Answer)[] = [...left];
  for (const one of [...answers].sort((a, b) => a.at - b.at)) {
    entries.splice(one.at, 0, one);
  }
  // A topic with no views shows nothing at all.
  if (entries.length === 0) {
    return null;
  }
  return (
    <Section>
      <p className="topic-views-about">
        Your own words, picked out by AI. Oldest first.
      </p>
      <ol className="found">
        {entries.map((entry, at) =>
          "view_id" in entry ? (
            <ViewRow
              key={entry.view_id}
              noteId={noteId}
              view={entry}
              at={at}
              onAnswer={answer}
              focus={focusFor(entry.view_id)}
            />
          ) : (
            <AnsweredRow
              key={`answered:${entry.key}`}
              answer={entry}
              onUndo={onUndo}
            />
          ),
        )}
      </ol>
      {failed && <p role="alert">{failed}</p>}
    </Section>
  );
}

export function TopicViews({ noteId }: Readonly<{ noteId: string }>) {
  // Answers are about one note, and go when the panel shows another.
  return <Listed key={noteId} noteId={noteId} />;
}
