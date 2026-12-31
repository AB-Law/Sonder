/** A graph once read: the bar, then the drawing or the list. */
import { useMemo, useReducer, useRef, type KeyboardEvent } from "react";

import { countOf, type Filters } from "../../shared/graph/filters";
import { GraphBar } from "../../shared/graph/GraphBar";
import { GraphBoard, type Zoom } from "../../shared/graph/GraphBoard";
import { GraphKey } from "../../shared/graph/GraphKey";
import { GraphList } from "../../shared/graph/GraphList";
import {
  noteName,
  type Graph,
  type OnPick,
  type Picked,
} from "../../shared/graph/model";
import { typeMarks, type Mark } from "../../shared/graph/typeMarks";
import type { Explored } from "./exploreApi";
import { PickedPanel } from "./PickedPanel";
import { useFind } from "./useFind";
import { usePicked } from "./usePicked";

/** The design's keys: + and - zoom, 0 fits, L lists. */
function keyAction(
  event: KeyboardEvent,
  zoom: Zoom | null,
  list: () => void,
): void {
  // Letters typed in the search box or a list are not keys for the graph.
  const typing =
    event.target instanceof HTMLInputElement ||
    event.target instanceof HTMLSelectElement;
  if (typing || event.ctrlKey || event.metaKey || event.altKey) {
    return;
  }
  const actions: Partial<Record<string, () => void>> = {
    "+": () => zoom?.zoomIn(),
    "=": () => zoom?.zoomIn(),
    "-": () => zoom?.zoomOut(),
    "0": () => zoom?.fit(),
    l: list,
    L: list,
  };
  const action = actions[event.key];
  if (action) {
    event.preventDefault();
    action();
  }
}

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
    <div className="explore-more">
      <p role="status">
        Showing {graph.notes.length - 1} of {total} {which} notes, the closest
        first.
      </p>
      {onFirst && (
        <button type="button" className="explore-tool" onClick={onFirst}>
          Back to the closest
        </button>
      )}
      {next !== null && (
        <button
          type="button"
          className="explore-tool"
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

/** What was chosen may have been filtered away, or be on another page. */
function Panel({
  graph,
  picked,
  onClose,
}: {
  graph: Graph;
  picked: Picked | null;
  onClose: () => void;
}) {
  const drawn =
    picked &&
    [...graph.notes, ...graph.links].some((one) => one.id === picked.id);
  return drawn ? (
    <PickedPanel graph={graph} picked={picked} onClose={onClose} />
  ) : null;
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

/** The drawing, or the same as a list. */
function Drawn({
  graph,
  marks,
  asList,
  zoom,
  chosen,
  onPick,
}: {
  graph: Graph;
  marks: Map<string, Mark>;
  asList: boolean;
  zoom: React.RefObject<Zoom | null>;
  chosen: string | null;
  onPick: OnPick;
}) {
  return asList ? (
    <GraphList graph={graph} marks={marks} onPick={onPick} />
  ) : (
    <GraphBoard
      ref={zoom}
      graph={graph}
      marks={marks}
      chosen={chosen}
      onPick={onPick}
    />
  );
}

function Heading({ graph }: { graph: Graph }) {
  return (
    <div className="explore-top">
      <h1>{noteName(graph.notes[0])}</h1>
    </div>
  );
}

export function Explorer(props: Props) {
  const { noteId, explored, filters, onFilters, onMore } = props;
  const { graph, typeNames, choices } = explored;
  const marks = useMemo(() => typeMarks(typeNames), [typeNames]);
  const [asList, toggle] = useReducer((list: boolean) => !list, false);
  const zoom = useRef<Zoom>(null);
  const body = useRef<HTMLDivElement>(null);
  const { picked, pick, close } = usePicked();
  const { said, find, forget } = useFind({
    noteId,
    graph,
    filters,
    body,
    onPage: onMore,
  });
  // A search still on its way must not bring the old filters back.
  const narrow = (next: Filters) => {
    forget();
    onFilters(next);
  };

  return (
    <div
      ref={body}
      className="explore-body"
      onKeyDown={(event) => {
        keyAction(event, zoom.current, toggle);
      }}
    >
      <div className="explore-graph">
        <Heading graph={graph} />
        <GraphBar
          zoom={zoom}
          asList={asList}
          onList={toggle}
          filters={filters}
          onFilters={narrow}
          choices={choices}
          onFind={find}
        />
        <p role="status" className="explore-quiet">
          {said || alone(graph, filters)}
        </p>
        <Drawn
          graph={graph}
          marks={marks}
          asList={asList}
          zoom={zoom}
          chosen={picked?.kind === "link" ? picked.id : null}
          onPick={pick}
        />
        <More {...props} />
        <GraphKey graph={graph} marks={marks} />
      </div>
      <Panel graph={graph} picked={picked} onClose={close} />
    </div>
  );
}
