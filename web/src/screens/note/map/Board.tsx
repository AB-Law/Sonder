/** The boxes, the arrows between them and what each arrow says. */
import { useId, useLayoutEffect, useRef } from "react";

import type { Place } from "../../../api/client";
import { AiMark } from "../../../shared/AiMark";
import { at, Box, type Move } from "./Box";
import { KINDS } from "../../../shared/linkKinds";
import { boardSize, type MapBox, type Spread } from "./layout";
import { edge, useBoxSizes } from "./lineEnds";
import { phrase, type MapLink } from "./links";

/** Names of lines between the same two boxes are stacked this far apart. */
const LINE_HEIGHT = 30;

interface Props {
  boxes: MapBox[];
  links: MapLink[];
  noteName: string;
  spread: Spread;
  onMove: Move;
  onPick: (linkId: string, opener: HTMLElement) => void;
}

interface Line {
  each: MapLink;
  from: Place;
  to: Place;
  /** Where the name goes. */
  middle: Place;
}

/** A link to a note with no box is left to the list. */
function useLines(boxes: MapBox[], links: MapLink[]) {
  const board = useRef<HTMLDivElement>(null);
  const sizes = useBoxSizes(board, boxes.map((box) => box.id).join());
  const found = new Map(boxes.map((box) => [box.id, box]));
  const lines = links.flatMap((each, index): Line[] => {
    const from = found.get(each.link.from_note_id);
    const to = found.get(each.link.to_note_id);
    if (!from || !to) {
      return [];
    }
    const nth = links
      .slice(0, index)
      .filter((other) => other.otherId === each.otherId).length;
    const start = edge(from.place, to.place, sizes.get(from.id));
    const end = edge(to.place, from.place, sizes.get(to.id));
    const middle = {
      x: (start.x + end.x) / 2,
      y: (start.y + end.y) / 2 + nth * LINE_HEIGHT,
    };
    return [{ each, from: start, to: end, middle }];
  });
  return { board, lines };
}

/** A board bigger than its space opens with the note in the middle of it. */
function useCentred() {
  const scroll = useRef<HTMLDivElement>(null);
  useLayoutEffect(() => {
    const view = scroll.current;
    if (view) {
      view.scrollLeft = (view.scrollWidth - view.clientWidth) / 2;
      view.scrollTop = (view.scrollHeight - view.clientHeight) / 2;
    }
  }, []);
  return scroll;
}

function Arrows({ lines }: { lines: Line[] }) {
  const head = useId();
  return (
    <svg className="map-lines" aria-hidden="true">
      <marker
        id={head}
        viewBox="0 0 10 10"
        refX="10"
        refY="5"
        markerWidth="7"
        markerHeight="7"
        orient="auto"
      >
        <path d="M0 0 10 5 0 10z" />
      </marker>
      {/* Its own origin is the middle, so lines use the boxes' numbers. */}
      <svg x="50%" y="50%" overflow="visible">
        {lines.map(({ each, from, to }) => (
          <line
            key={each.link.id}
            className={each.link.origin === "ai" ? "by-ai" : undefined}
            markerEnd={`url(#${head})`}
            x1={from.x}
            y1={from.y}
            x2={to.x}
            y2={to.y}
          />
        ))}
      </svg>
    </svg>
  );
}

export function Board(props: Props) {
  const { boxes, links, noteName, spread, onMove, onPick } = props;
  const { board, lines } = useLines(boxes, links);
  const scroll = useCentred();
  return (
    <div className="map-scroll" ref={scroll}>
      <div className="map-board" ref={board} style={boardSize(boxes, spread)}>
        <Arrows lines={lines} />
        {lines.map(({ each, middle }) => (
          <button
            key={each.link.id}
            type="button"
            className="map-kind"
            style={at(middle)}
            aria-label={`${each.link.origin === "ai" ? "AI link: " : ""}${phrase(each, noteName)}, show source`}
            onClick={(event) => {
              onPick(each.link.id, event.currentTarget);
            }}
          >
            {each.link.origin === "ai" && (
              <>
                <AiMark />{" "}
              </>
            )}
            {KINDS[each.link.kind]}
          </button>
        ))}
        {boxes.map((box) => (
          <Box key={box.id} box={box} onMove={onMove} />
        ))}
      </div>
    </div>
  );
}
