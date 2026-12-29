/** The boxes, the lines between them and what each line says. */
import type { OutgoingLink, Place } from "../../../api/client";
import { AiMark } from "../../../shared/AiMark";
import { at, Box, type Move } from "./Box";
import { KINDS } from "./kinds";
import { boardSize, type MapBox, type Spread } from "./layout";

/** Names of lines between the same two boxes are stacked this far apart. */
const LINE_HEIGHT = 30;

interface Props {
  boxes: MapBox[];
  links: OutgoingLink[];
  spread: Spread;
  onMove: Move;
  onPick: (linkId: string, opener: HTMLElement) => void;
}

interface Line {
  link: OutgoingLink["link"];
  name: string;
  from: Place;
  to: Place;
  /** How many lines to the same box come before this one. */
  nth: number;
}

function linesBetween(boxes: MapBox[], links: OutgoingLink[]): Line[] {
  const found = new Map(boxes.map((box) => [box.id, box]));
  return links.flatMap(({ link }, index) => {
    const from = found.get(link.from_note_id);
    const to = found.get(link.to_note_id);
    if (!from || !to) {
      return [];
    }
    const earlier = links
      .slice(0, index)
      .filter((other) => other.link.to_note_id === link.to_note_id);
    const nth = earlier.length;
    return [{ link, name: to.name, from: from.place, to: to.place, nth }];
  });
}

function middle({ from, to, nth }: Line): Place {
  return { x: (from.x + to.x) / 2, y: (from.y + to.y) / 2 + nth * LINE_HEIGHT };
}

export function Board({ boxes, links, spread, onMove, onPick }: Props) {
  const lines = linesBetween(boxes, links);
  return (
    <div className="map-scroll">
      <div className="map-board" style={boardSize(boxes, spread)}>
        <svg className="map-lines" aria-hidden="true">
          {/* Its own origin is the middle, so lines use the boxes' numbers. */}
          <svg x="50%" y="50%" overflow="visible">
            {lines.map(({ link, from, to }) => (
              <line
                key={link.id}
                className={link.origin === "ai" ? "by-ai" : undefined}
                x1={from.x}
                y1={from.y}
                x2={to.x}
                y2={to.y}
              />
            ))}
          </svg>
        </svg>
        {lines.map((line) => (
          <button
            key={line.link.id}
            type="button"
            className="map-kind"
            style={at(middle(line))}
            aria-label={`${line.link.origin === "ai" ? "AI link: " : ""}${KINDS[line.link.kind]} ${line.name}, change link`}
            onClick={(event) => {
              onPick(line.link.id, event.currentTarget);
            }}
          >
            {line.link.origin === "ai" && (
              <>
                <AiMark />{" "}
              </>
            )}
            {KINDS[line.link.kind]}
          </button>
        ))}
        {boxes.map((box) => (
          <Box key={box.id} box={box} onMove={onMove} />
        ))}
      </div>
    </div>
  );
}
