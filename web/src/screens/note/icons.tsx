/** The toolbar's line drawings, as in the design. */
const SHAPES = {
  bullets: "M9 6h11M9 12h11M9 18h11M4 6h.01M4 12h.01M4 18h.01",
  numbers: "M10 6h10M10 12h10M10 18h10M4 5h1v4M4 15h2l-2 4h2",
  centre: "M4 6h16M7 12h10M5 18h14",
  divider: "M4 12h16",
} as const;

export function Icon({ shape }: { shape: keyof typeof SHAPES }) {
  return (
    <svg className="note-icon" viewBox="0 0 24 24" aria-hidden="true">
      <path d={SHAPES[shape]} />
    </svg>
  );
}
