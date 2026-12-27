import { LINKS, NOTES, type Note, type Spot } from "./notes";

type Pair = readonly [number, number];

interface Props {
  place: (note: Note) => Spot | undefined;
  stage: number;
  chosen: number | null;
}

function ends([x1, y1]: Spot, [x2, y2]: Spot) {
  return {
    x1: `${String(x1)}%`,
    y1: `${String(y1)}%`,
    x2: `${String(x2)}%`,
    y2: `${String(y2)}%`,
  };
}

/** Where a link runs and from which stage, if both its notes are on screen. */
function route([first, second]: Pair, place: Props["place"]) {
  const from = NOTES[first];
  const to = NOTES[second];
  const start = from && place(from);
  const end = to && place(to);
  return start && end
    ? { line: ends(start, end), from: Math.max(from.from, to.from) }
    : null;
}

interface LinkProps extends Props {
  pair: Pair;
  travelling: boolean;
}

function Link({ pair, travelling, place, stage, chosen }: LinkProps) {
  const found = route(pair, place);
  if (!found) {
    return null;
  }
  const shown = found.from <= stage ? "shown" : "";
  const picked = chosen !== null && pair.includes(chosen) ? "chosen" : "";

  return (
    <g>
      <line pathLength={1} className={`${shown} ${picked}`} {...found.line} />
      {travelling && <line className={`pulse ${shown}`} {...found.line} />}
    </g>
  );
}

/** The lines between notes, with a light travelling along every third one. */
export function Links(props: Props) {
  return (
    <svg aria-hidden="true">
      {LINKS.map((pair, index) => (
        <Link
          key={pair.join("-")}
          pair={pair}
          travelling={index % 3 === 0}
          {...props}
        />
      ))}
    </svg>
  );
}
