/** The top few connections from "Me", read only: they are answered there. */
import { AiMark } from "../../shared/AiMark";
import { ME_ADDRESS } from "../../shared/libraryAddress";
import { notePath } from "../../shared/noteAddress";
import { useLoad } from "../../shared/useLoad";
import type { Connection } from "../../api/client";
import { readConnections } from "./connectionsApi";
import { followInApp } from "./RowLink";

type Note = Connection["notes"][number];

function Quoted({ note }: { note: Note }) {
  const address = notePath(note.note_id, note.passage_id);
  return (
    <blockquote className="mt-1.5 border-l-3 border-control pl-3.5 font-writing text-[17px] leading-relaxed">
      “{note.quote}”{" "}
      <a
        href={address}
        className="inline-block py-1 font-sans text-[13px] text-accent underline"
        onClick={(event) => {
          followInApp(event, address);
        }}
      >
        {note.name || "Untitled"}
      </a>
    </blockquote>
  );
}

function Found({ connection }: { connection: Connection }) {
  return (
    <li className="border-t border-line px-2.5 py-3 wrap-anywhere">
      <p className="mb-1.5">
        <AiMark /> {connection.reason}
      </p>
      {connection.notes.map((note) => (
        <Quoted key={note.note_id} note={note} />
      ))}
    </li>
  );
}

/** Nothing at all while there is none to show. */
export function ConnectionsSection() {
  const { state } = useLoad(readConnections);
  if (state.kind === "failed") {
    // Offline, the page already says it may be out of date.
    return navigator.onLine ? (
      <p className="mt-8 px-2.5 text-quiet">Connections did not load.</p>
    ) : null;
  }
  if (state.kind === "loading" || state.value.length === 0) {
    return null;
  }
  const me = `/${ME_ADDRESS}`;
  return (
    <section aria-labelledby="connections-title">
      <h2 id="connections-title" className="mt-8 mb-1.5 text-sm font-semibold">
        Connections
      </h2>
      <ul>
        {state.value.map((connection) => (
          <Found key={connection.connection_id} connection={connection} />
        ))}
      </ul>
      <a
        href={me}
        className="flex min-h-11 items-center justify-self-start text-accent underline"
        onClick={(event) => {
          followInApp(event, me);
        }}
      >
        All connections on “Me”
      </a>
    </section>
  );
}
