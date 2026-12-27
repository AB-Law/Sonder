import "./threads.css";

const FIRST = "M20 160C90 160 90 50 170 50S250 120 320 120S370 40 420 40";
const SECOND = "M20 160C110 160 140 220 200 220S260 200 300 200";
const BRANCH = "M170 50C240 50 240 200 300 200";

// x, y, radius and whether it is gold.
const DOTS = [
  [20, 160, 8, true],
  [170, 50, 11, false],
  [320, 120, 8, false],
  [300, 200, 7, false],
  [420, 40, 6, true],
  [200, 220, 6, false],
] as const;

/** Linked dots with a light running along the links. Decoration only. */
export function Threads() {
  return (
    <svg className="threads" viewBox="0 0 440 240" aria-hidden="true">
      <path d={FIRST} />
      <path d={`${SECOND}${BRANCH}`} />
      <path className="pulse" d={FIRST} />
      <path className="pulse" d={SECOND} />
      {DOTS.map(([x, y, radius, gold]) => (
        <circle
          key={`${String(x)}-${String(y)}`}
          className={gold ? "gold" : undefined}
          cx={x}
          cy={y}
          r={radius}
        />
      ))}
    </svg>
  );
}
