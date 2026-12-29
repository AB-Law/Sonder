/** One connection: why, the words from each note, then Keep and Reject. */
import type { MouseEvent } from "react";

import { AiMark } from "../../../shared/AiMark";
import { BUTTON } from "../../../shared/controlStyles";
import { notePath, openNote } from "../../../shared/noteAddress";
import type { Connection, Source } from "./meApi";
import { aboutConnection, aboutSource } from "./meWords";

type Note = Connection["notes"][number];

/** Opens in place, unless the click asks for a new tab or window. */
function open(event: MouseEvent, { note_id, passage_id }: Note) {
  if (event.ctrlKey || event.metaKey || event.shiftKey) {
    return;
  }
  event.preventDefault();
  openNote(note_id, passage_id);
}

function Quoted({ note, source }: { note: Note; source: Source | undefined }) {
  return (
    <li className="flex min-w-0 flex-col rounded-xl border border-line bg-panel px-4 py-3.5 wrap-anywhere">
      <blockquote className="mb-1 flex-1 font-writing text-[17px] leading-relaxed">
        “{note.quote}”
      </blockquote>
      <a
        href={notePath(note.note_id, note.passage_id)}
        className="flex min-h-11 items-center text-sm text-accent underline"
        onClick={(event) => {
          open(event, note);
        }}
      >
        {note.name || "Untitled"}
      </a>
      <p className="text-xs text-quiet">{aboutSource(source)}</p>
    </li>
  );
}

interface Props {
  connection: Connection;
  sources: Map<string, Source>;
  onAnswer: (to: "kept" | "rejected") => void;
}

export function ConnectionCard({ connection, sources, onAnswer }: Props) {
  const kept = connection.state === "kept";
  const reason = `reason-${connection.connection_id}`;
  const answer = `${BUTTON} min-w-24 flex-1 sm:flex-none`;
  return (
    <article aria-labelledby={reason} className="border-t border-line py-6">
      <p className="flex items-center gap-1.5 text-sm text-quiet">
        <AiMark />
        {aboutConnection(connection)}
      </p>
      <h2
        id={reason}
        className="mt-1.5 mb-3.5 font-writing text-[21px] leading-snug wrap-anywhere sm:text-2xl"
      >
        {connection.reason}
      </h2>
      <ul className="grid gap-3 sm:grid-cols-[repeat(auto-fit,minmax(220px,1fr))]">
        {connection.notes.map((note) => (
          <Quoted
            key={note.note_id}
            note={note}
            source={sources.get(note.note_id)}
          />
        ))}
      </ul>
      {connection.level === "local_only" && (
        <p className="mt-3 text-sm text-quiet">
          Compared on this computer only, because one note is private.
        </p>
      )}
      <div className="mt-3 flex gap-2">
        {!kept && (
          <button
            type="button"
            className={answer}
            aria-describedby={reason}
            onClick={() => {
              onAnswer("kept");
            }}
          >
            Keep
          </button>
        )}
        <button
          type="button"
          className={answer}
          aria-describedby={reason}
          onClick={() => {
            onAnswer("rejected");
          }}
        >
          {kept ? "Remove" : "Reject"}
        </button>
      </div>
    </article>
  );
}
