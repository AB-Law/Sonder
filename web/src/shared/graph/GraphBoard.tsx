/** The drawing of a graph: each note a button, and each link's words one too. */
import {
  useImperativeHandle,
  useMemo,
  type KeyboardEvent,
  type Ref,
} from "react";

import { useMediaQuery } from "../useMediaQuery";
import { AiMark } from "../AiMark";
import { KINDS } from "../linkKinds";
import { dotThatWay } from "./arrows";
import type { Drawing } from "./drawing";
import {
  byId,
  countWords,
  isAi,
  isCount,
  kindOf,
  linkName,
  noteName,
  type Graph,
  type GraphNote,
  type OnPick,
} from "./model";
import { NARROW, placesFor, WIDE, type Place } from "./places";
import { DotMark } from "./DotMark";
import type { Mark } from "./typeMarks";
import { useDrawing } from "./useDrawing";
import "./graph.css";

/** The names of this many notes show however far out the drawing is. */
const ALWAYS_NAMED = 30;

export type Zoom = Pick<Drawing, "zoomIn" | "zoomOut" | "fit">;

interface Props {
  graph: Graph;
  marks: Map<string, Mark>;
  /** The chosen link, whose words always show. */
  chosen: string | null;
  onPick: OnPick;
  ref: Ref<Zoom>;
}

interface DotProps {
  note: GraphNote;
  place: Place;
  marks: Map<string, Mark>;
  near: boolean;
  onPick: OnPick;
  onFocus: () => void;
}

function Dot({ note, place, marks, near, onPick, onFocus }: DotProps) {
  return (
    <button
      type="button"
      data-note={note.id}
      data-near={near}
      className={note.steps === 0 ? "graph-dot graph-middle" : "graph-dot"}
      style={{ left: place.x, top: place.y }}
      aria-label={`${noteName(note)}, ${kindOf(note)}`}
      onFocus={onFocus}
      onClick={(event) => {
        onPick({ kind: "note", id: note.id }, event.currentTarget);
      }}
    >
      <DotMark note={note} marks={marks} />
      <span className="graph-name">{noteName(note)}</span>
      {note.group?.separate && (
        <span className="graph-separate">Separate space</span>
      )}
    </button>
  );
}

function Words({ graph, chosen, onPick }: Omit<Props, "ref" | "marks">) {
  const notes = byId(graph.notes);
  const near = new Set(graph.notes.slice(0, ALWAYS_NAMED).map(({ id }) => id));
  return graph.links.map((link) => {
    const middle = [link.from, link.to].some(
      (end) => notes.get(end)?.steps === 0,
    );
    return (
      <button
        key={link.id}
        type="button"
        data-link={link.id}
        data-middle={middle}
        data-near={near.has(link.from) && near.has(link.to)}
        data-chosen={chosen === link.id}
        className="graph-words"
        aria-label={linkName(link, notes)}
        onClick={(event) => {
          onPick({ kind: "link", id: link.id }, event.currentTarget);
        }}
      >
        {isAi(link) && (
          <>
            <AiMark />{" "}
          </>
        )}
        {isCount(link) ? countWords(link) : KINDS[link.kind]}
      </button>
    );
  });
}

export function GraphBoard({ graph, marks, chosen, onPick, ref }: Props) {
  const spread = useMediaQuery("(max-width: 720px)") ? NARROW : WIDE;
  const places = useMemo(() => placesFor(graph, spread), [graph, spread]);
  const { canvas, layer, yours, ai, controls } = useDrawing(
    graph,
    places,
    onPick,
  );
  useImperativeHandle(ref, () => controls, [controls]);

  function arrow(event: KeyboardEvent<HTMLDivElement>) {
    const from = event.target instanceof HTMLElement ? event.target : null;
    const to = dotThatWay(places, from?.dataset.note ?? "", event.key);
    if (to) {
      event.preventDefault();
      event.currentTarget
        .querySelector<HTMLElement>(`[data-note="${to}"]`)
        ?.focus({ preventScroll: true });
    }
  }

  return (
    <div className="graph-board" onKeyDown={arrow}>
      <span ref={yours} className="graph-yours" hidden />
      <span ref={ai} className="graph-ai" hidden />
      <div ref={canvas} className="graph-canvas" aria-hidden="true" />
      <div ref={layer} className="graph-layer">
        {graph.notes.map((note, index) => (
          <Dot
            key={note.id}
            note={note}
            place={places.get(note.id) ?? { x: 0, y: 0 }}
            marks={marks}
            near={index < ALWAYS_NAMED}
            onPick={onPick}
            onFocus={() => {
              controls.show(note.id);
            }}
          />
        ))}
        <Words graph={graph} chosen={chosen} onPick={onPick} />
      </div>
    </div>
  );
}
