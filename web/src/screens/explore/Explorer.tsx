/** The graph around one note, once read. */
import { countOf, type Filters } from "../../shared/graph/filters";
import { GraphView } from "../../shared/graph/GraphView";
import { noteName, type Graph } from "../../shared/graph/model";
import { findNear, type Explored } from "./exploreApi";

interface Props {
  noteId: string;
  explored: Explored;
  filters: Filters;
  onFilters: (filters: Filters) => void;
  /** Set once a page other than the first is shown. */
  onFirst: (() => void) | null;
  onMore: (after: number) => void;
}

function More({
  explored,
  filters,
  onFirst,
  onMore,
}: Omit<Props, "noteId" | "onFilters">) {
  const { total, next, graph } = explored;
  if (next === null && !onFirst) {
    return null;
  }
  const which = countOf(filters) > 0 ? "matching" : "linked";
  return (
    <div className="graph-more">
      <p role="status">
        Showing {graph.notes.length - 1} of {total} {which} notes, the closest
        first.
      </p>
      {onFirst && (
        <button type="button" className="graph-tool" onClick={onFirst}>
          Back to the closest
        </button>
      )}
      {next !== null && (
        <button
          type="button"
          className="graph-tool"
          onClick={() => {
            onMore(next);
          }}
        >
          Show the next ones
        </button>
      )}
    </div>
  );
}

/** What to say when there is no dot but the middle one. */
function alone(graph: Graph, filters: Filters): string {
  if (graph.notes.length > 1) {
    return "";
  }
  return countOf(filters) > 0
    ? "Nothing here matches."
    : "Nothing is linked to this note yet.";
}

export function Explorer(props: Props) {
  const { noteId, explored, filters } = props;
  const { graph } = explored;
  return (
    <GraphView
      graph={graph}
      typeNames={explored.typeNames}
      choices={explored.choices}
      filters={filters}
      onFilters={props.onFilters}
      search={(words) => findNear(noteId, words, filters)}
      onPage={props.onMore}
      heading={
        <div className="explore-top">
          <h1>{noteName(graph.notes[0])}</h1>
        </div>
      }
      alone={alone(graph, filters)}
      more={<More {...props} />}
    />
  );
}
