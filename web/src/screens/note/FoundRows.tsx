/** One row of "Found in this note": a link, a found item, or your answer. */
import type { ListedItem, ListedLink, Question } from "../../api/client";
import { AiMark } from "../../shared/AiMark";
import { notePath, openNote } from "../../shared/noteAddress";
import {
  answerQuestion,
  makeNote,
  putItemBack,
  putLinkBack,
  rejectItem,
  removeAiLink,
  takeBackAnswer,
} from "./foundApi";
import { showParagraph } from "./showParagraph";
import type { Answer, Answering } from "./useAnswers";

const KINDS: Record<ListedItem["kind"], string> = {
  person: "Person",
  place: "Place",
  idea: "Idea",
};

export interface RowProps {
  noteId: string;
  at: number;
  onAnswer: (answering: Answering) => void;
}

export function NoteAnchor({ id, name }: { id: string; name: string }) {
  return (
    <a
      href={notePath(id)}
      onClick={(event) => {
        // With a modifier the browser opens it in a new tab, as for any link.
        if (!event.ctrlKey && !event.metaKey && !event.shiftKey) {
          event.preventDefault();
          openNote(id);
        }
      }}
    >
      {name || "Untitled note"}
    </a>
  );
}

/** The sentence it came from. Pressing it shows the place in the note. */
function Quote({ text, passage }: { text: string; passage: string }) {
  return (
    <button
      type="button"
      className="found-quote"
      title="Show it in the note"
      onClick={() => {
        showParagraph(passage);
      }}
    >
      “{text}”
    </button>
  );
}

export function LinkRow({
  noteId,
  at,
  onAnswer,
  link,
}: RowProps & { link: ListedLink }) {
  const remove = async () =>
    (await removeAiLink(link.link_id))
      ? { words: "Link removed.", undo: () => putLinkBack(noteId, link) }
      : null;
  return (
    <li>
      <p className="found-what">
        <AiMark /> Linked to{" "}
        <NoteAnchor id={link.to_note_id} name={link.name} />
      </p>
      {link.passage_id && link.quote && (
        <Quote text={link.quote} passage={link.passage_id} />
      )}
      <div className="found-choices">
        <button
          type="button"
          className="note-tool"
          aria-label={`Remove link to ${link.name || "Untitled note"}`}
          onClick={() => {
            onAnswer({ key: `link:${link.link_id}`, at, run: remove });
          }}
        >
          Remove link
        </button>
      </div>
    </li>
  );
}

/** A doubtful match with one of your notes. Nothing is joined until "Yes". */
export function QuestionRow({
  at,
  onAnswer,
  question,
}: Omit<RowProps, "noteId"> & { question: Question }) {
  const { suggestion_id: id, target_note_id: target } = question;
  const name = question.target_name || "Untitled note";
  const send = (yes: boolean) => {
    onAnswer({
      key: `question:${id}`,
      at,
      run: async () =>
        (await answerQuestion(id, yes))
          ? {
              words: yes ? `Linked to ${name}.` : "Not linked.",
              undo: () => takeBackAnswer(id),
            }
          : null,
    });
  };
  return (
    <li>
      <p className="found-what">
        <AiMark /> Is this your note{" "}
        {target && <NoteAnchor id={target} name={name} />}?
      </p>
      <Quote text={question.quote} passage={question.passage_id} />
      <div className="found-choices">
        <button
          type="button"
          className="note-tool"
          aria-label={`Yes, link it to ${name}`}
          onClick={() => {
            send(true);
          }}
        >
          Yes, link it
        </button>
        <button
          type="button"
          className="note-tool"
          aria-label={`No, this is not ${name}`}
          onClick={() => {
            send(false);
          }}
        >
          No
        </button>
      </div>
    </li>
  );
}

async function made(noteId: string, item: ListedItem) {
  const note = await makeNote(noteId, item);
  if (!note) {
    return null;
  }
  const warning = note.private
    ? ""
    : " It could not be marked private: check who may read it.";
  return {
    words: `Note made for ${item.name}, and linked.${warning}`,
    made: note.noteId,
  };
}

export function ItemRow({
  noteId,
  at,
  onAnswer,
  item,
}: RowProps & { item: ListedItem }) {
  const key = `item:${item.entity_id}`;
  const [first] = item.places;
  const reject = async () =>
    (await rejectItem(item))
      ? { words: "Removed.", undo: () => putItemBack(noteId, item) }
      : null;
  return (
    <li>
      <p className="found-what">
        <AiMark /> {KINDS[item.kind]}: <strong>{item.name}</strong>
      </p>
      {first && <Quote text={first.quote} passage={first.passage_id} />}
      <div className="found-choices">
        <button
          type="button"
          className="note-tool"
          aria-label={`Make a note for ${item.name}`}
          onClick={() => {
            onAnswer({ key, at, run: () => made(noteId, item) });
          }}
        >
          Make a note
        </button>
        <button
          type="button"
          className="note-tool"
          aria-label={`Reject ${item.name}`}
          onClick={() => {
            onAnswer({ key, at, run: reject });
          }}
        >
          Reject
        </button>
      </div>
    </li>
  );
}

/**
 * The focus was on the button that is now gone, so it is on nothing. If you have
 * moved it elsewhere while the answer was on its way, it stays there.
 */
function takeLostFocus(button: HTMLButtonElement | null) {
  if (document.activeElement === document.body) {
    button?.focus();
  }
}

/** Takes the row's place, and takes the focus its button had. */
export function AnsweredRow({
  answer,
  onUndo,
}: {
  answer: Answer;
  onUndo: (answer: Answer) => void;
}) {
  return (
    <li className="found-answered">
      <span aria-live="polite">{answer.words}</span>{" "}
      {answer.made && <NoteAnchor id={answer.made} name="Open it" />}
      {answer.undo && (
        <button
          type="button"
          className="found-undo"
          ref={takeLostFocus}
          onClick={() => {
            onUndo(answer);
          }}
        >
          Undo
        </button>
      )}
    </li>
  );
}
