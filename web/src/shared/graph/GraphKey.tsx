/** What the lines and the marks on screen mean. */
import { AiMark } from "../AiMark";
import type { Graph } from "./model";
import { TypeMark } from "./TypeMark";
import { NO_TYPE, type Mark } from "./typeMarks";
import "./graph.css";

export function GraphKey({
  graph,
  marks,
}: {
  graph: Graph;
  marks: Map<string, Mark>;
}) {
  const types = [
    ...new Set(
      graph.notes
        .filter((note) => !note.group && !note.found)
        .map((note) => note.type),
    ),
  ];
  return (
    <div className="graph-key">
      <span>
        <i className="graph-line" aria-hidden="true" /> Your link
      </span>
      <span>
        <i className="graph-line graph-line-ai" aria-hidden="true" />
        <AiMark /> AI’s link
      </span>
      {graph.notes.some((note) => note.found) && (
        <span>
          <i className="found-mark found-key" aria-hidden="true" /> Found by AI,
          no note
        </span>
      )}
      {types.map((type) => (
        <span key={type ?? ""}>
          <TypeMark mark={marks.get(type ?? "") ?? NO_TYPE} />{" "}
          {type ?? "No type"}
        </span>
      ))}
    </div>
  );
}
