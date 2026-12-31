/**
 * A graph once read, on any screen: the bar, the drawing or the list, the key
 * and the chosen note or link.
 */
import {
  useMemo,
  useReducer,
  useRef,
  type KeyboardEvent,
  type ReactNode,
} from "react";

import type { Choices, Filters } from "./filters";
import { GraphBar } from "./GraphBar";
import { GraphBoard, type Zoom } from "./GraphBoard";
import { GraphKey } from "./GraphKey";
import { GraphList } from "./GraphList";
import type { Graph, OnPick, Picked } from "./model";
import { PickedPanel } from "./PickedPanel";
import { typeMarks, type Mark } from "./typeMarks";
import { useFind, type Found, type Search } from "./useFind";
import { useFinds } from "./useFinds";
import { usePicked } from "./usePicked";
import "./graphView.css";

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

interface Props<F extends Found> {
  graph: Graph;
  /** Every type a dot can have, in the order their marks are given. */
  typeNames: string[];
  /** What the filters offer. */
  choices: Choices;
  filters: Filters;
  onFilters: (filters: Filters) => void;
  search: Search<F>;
  /** Reads the page that starts here. */
  onPage: (after: number, found: F) => void;
  /** Opens a dot that is a group of notes. */
  onGroup?: (groupId: string) => void;
  /** Above the bar. */
  heading: ReactNode;
  /** Said when there is nothing to draw, or empty. */
  alone: string;
  /** Below the drawing: the other pages. */
  more: ReactNode;
}

export function GraphView<F extends Found>(props: Props<F>) {
  const { filters, onFilters } = props;
  const { graph, ...found } = useFinds(props.graph, filters);
  const marks = useMemo(() => typeMarks(props.typeNames), [props.typeNames]);
  const [asList, toggle] = useReducer((list: boolean) => !list, false);
  const zoom = useRef<Zoom>(null);
  const body = useRef<HTMLDivElement>(null);
  const { picked, pick, close } = usePicked(graph, props.onGroup);
  const { said, find, forget } = useFind({
    graph,
    read: props.graph,
    search: props.search,
    body,
    onPage: props.onPage,
  });
  // A search still on its way must not bring the old filters back.
  const narrow = (next: Filters) => {
    forget();
    onFilters(next);
  };

  return (
    <div
      ref={body}
      className="graph-view"
      onKeyDown={(event) => {
        keyAction(event, zoom.current, toggle);
      }}
    >
      <div className="graph-view-column">
        {props.heading}
        <GraphBar
          zoom={zoom}
          asList={asList}
          onList={toggle}
          filters={filters}
          onFilters={narrow}
          choices={props.choices}
          onFind={find}
          showFound={found.on}
          onShowFound={found.show}
        />
        <p role="status" className="graph-quiet">
          {said || found.said || props.alone}
        </p>
        <Drawn
          graph={graph}
          marks={marks}
          asList={asList}
          zoom={zoom}
          chosen={picked?.kind === "link" ? picked.id : null}
          onPick={pick}
        />
        {props.more}
        <GraphKey graph={graph} marks={marks} />
      </div>
      <Panel graph={graph} picked={picked} onClose={close} />
    </div>
  );
}
