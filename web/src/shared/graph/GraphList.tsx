/** The same notes and links as the drawing, as a list. */
import { AiMark } from "../AiMark";
import { KINDS } from "../linkKinds";
import {
  byId,
  countWords,
  isAi,
  isCount,
  kindOf,
  linkName,
  noteName,
  type Graph,
  type OnPick,
} from "./model";
import { DotMark } from "./DotMark";
import type { Mark } from "./typeMarks";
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
            {isAi(link) && (
              <>
                <AiMark />{" "}
              </>
            )}
            <button
              type="button"
              aria-label={linkName(link, notes)}
              onClick={(event) => {
                onPick({ kind: "link", id: link.id }, event.currentTarget);
              }}
            >
              {isCount(link) ? `${countWords(link)} to` : KINDS[link.kind]}{" "}
              {noteName(notes.get(link.to))}
            </button>
            {!isCount(link) && !isAi(link) && " · yours"}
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
            <DotMark note={note} marks={marks} />
            <button
              type="button"
              data-note={note.id}
              onClick={(event) => {
                onPick({ kind: "note", id: note.id }, event.currentTarget);
              }}
            >
              {noteName(note)}
            </button>
            {kindOf(note)}
          </p>
          <Links graph={graph} from={note.id} onPick={onPick} />
        </li>
      ))}
    </ul>
  );
}
