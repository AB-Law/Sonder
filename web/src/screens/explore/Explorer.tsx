/** A graph once read: the bar, then the drawing or the list. */
import { useMemo, useRef, useState, type KeyboardEvent } from "react";

import { GraphBoard, type Zoom } from "../../shared/graph/GraphBoard";
import { GraphKey } from "../../shared/graph/GraphKey";
import { GraphList } from "../../shared/graph/GraphList";
import { noteName } from "../../shared/graph/model";
import { typeMarks } from "../../shared/graph/typeMarks";
import type { Explored } from "./exploreApi";
import { PickedPanel } from "./PickedPanel";
import { usePicked } from "./usePicked";

interface BarProps {
  zoom: React.RefObject<Zoom | null>;
  asList: boolean;
  onList: () => void;
}

function Bar({ zoom, asList, onList }: BarProps) {
  const tools = [
    { words: "−", name: "Zoom out", run: () => zoom.current?.zoomOut() },
    { words: "+", name: "Zoom in", run: () => zoom.current?.zoomIn() },
    { words: "Fit", name: "Fit", run: () => zoom.current?.fit() },
  ];
  return (
    <div className="explore-bar" role="group" aria-label="View">
      {tools.map((tool) => (
        <button
          key={tool.name}
          type="button"
          className="explore-tool"
          aria-label={tool.name}
          disabled={asList}
          onClick={tool.run}
        >
          {tool.words}
        </button>
      ))}
      <button
        type="button"
        className="explore-tool"
        aria-pressed={asList}
        onClick={onList}
      >
        List
      </button>
    </div>
  );
}

/** The design's keys: + and - zoom, 0 fits, L lists. */
function keyAction(
  event: KeyboardEvent,
  zoom: Zoom | null,
  list: () => void,
): void {
  if (event.ctrlKey || event.metaKey || event.altKey) {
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
  explored: Explored;
  /** Set once a page other than the first is shown. */
  onFirst: (() => void) | null;
  onMore: (after: number) => void;
}

function More({ explored, onFirst, onMore }: Props) {
  const { total, next, graph } = explored;
  if (next === null && !onFirst) {
    return null;
  }
  return (
    <div className="explore-more">
      <p role="status">
        Showing {graph.notes.length - 1} of {total} linked notes, the closest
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

export function Explorer(props: Props) {
  const { graph, typeNames } = props.explored;
  const marks = useMemo(() => typeMarks(typeNames), [typeNames]);
  const [asList, setAsList] = useState(false);
  const zoom = useRef<Zoom>(null);
  const { picked, pick, close } = usePicked();
  const toggle = () => {
    setAsList((list) => !list);
  };

  return (
    <div
      className="explore-body"
      onKeyDown={(event) => {
        keyAction(event, zoom.current, toggle);
      }}
    >
      <div className="explore-graph">
        <div className="explore-top">
          <h1>{noteName(graph.notes[0])}</h1>
          <Bar zoom={zoom} asList={asList} onList={toggle} />
        </div>
        {graph.notes.length === 1 && (
          <p className="explore-quiet">Nothing is linked to this note yet.</p>
        )}
        {asList ? (
          <GraphList graph={graph} marks={marks} onPick={pick} />
        ) : (
          <GraphBoard
            ref={zoom}
            graph={graph}
            marks={marks}
            chosen={picked?.kind === "link" ? picked.id : null}
            onPick={pick}
          />
        )}
        <More {...props} />
        <GraphKey graph={graph} marks={marks} />
      </div>
      {picked && <PickedPanel graph={graph} picked={picked} onClose={close} />}
    </div>
  );
}
