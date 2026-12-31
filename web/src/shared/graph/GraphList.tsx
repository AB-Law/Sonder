/** The same notes and links as the drawing, as a list. */
import { AiMark } from "../AiMark";
import { KINDS } from "../linkKinds";
import { byId, noteName, sayLink, type Graph, type OnPick } from "./model";
import { TypeMark } from "./TypeMark";
import { NO_TYPE, type Mark } from "./typeMarks";
import "./graph.css";

interface Props {
  graph: Graph;
  marks: Map<string, Mark>;
  onPick: OnPick;
}

/** A link is listed under the note it starts from. */
function Links({
  graph,
  from,
  onPick,
}: Omit<Props, "marks"> & { from: string }) {
  const notes = byId(graph.notes);
  return (
    <ul>
      {graph.links
        .filter((link) => link.from === from)
        .map((link) => (
          <li key={link.id}>
            {link.origin === "ai" && (
              <>
                <AiMark />{" "}
              </>
            )}
            <button
              type="button"
              aria-label={`${sayLink(link, notes)}, ${link.origin === "ai" ? "AI's link" : "your link"}`}
              onClick={(event) => {
                onPick({ kind: "link", id: link.id }, event.currentTarget);
              }}
            >
              {KINDS[link.kind]} {noteName(notes.get(link.to))}
            </button>
            {link.origin !== "ai" && " · yours"}
          </li>
        ))}
    </ul>
  );
}

export function GraphList({ graph, marks, onPick }: Props) {
  return (
    <ul className="graph-list" aria-label="Notes and links">
      {graph.notes.map((note) => (
        <li key={note.id}>
          <p>
            <TypeMark mark={marks.get(note.type ?? "") ?? NO_TYPE} />
            <button
              type="button"
              data-note={note.id}
              onClick={(event) => {
                onPick({ kind: "note", id: note.id }, event.currentTarget);
              }}
            >
              {noteName(note)}
            </button>
            {note.type ?? "No type"}
          </p>
          <Links graph={graph} from={note.id} onPick={onPick} />
        </li>
      ))}
    </ul>
  );
}
