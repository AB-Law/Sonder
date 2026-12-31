/* The shapes of the design's menu, in docs/design/shared/shell.js. */
const SHAPES = {
  home: "M4 11l8-7 8 7M6 10v10h12V10",
  today: "M4 6h16v14H4zM4 10h16M8 3v4M16 3v4",
  inbox: "M4 13l3-8h10l3 8v6H4zM4 13h5l1 2h4l1-2h5",
  library: "M5 4v16M10 4v16M15 5l4 15",
  spaces: "M12 4l9 5-9 5-9-5zM3 14l9 5 9-5",
  explore:
    "M6 6a2 2 0 100-.1M18 8a2 2 0 100-.1M10 18a2 2 0 100-.1M8 7l8 1M7 8l2 8M16 10l-5 7",
  review: "M4 4h16v16H4zM8 12l3 3 5-6",
  search: "M11 4a7 7 0 100 14 7 7 0 000-14zM20 20l-4-4",
  assistant: "M4 5h16v11H9l-5 4z",
  settings: "M4 7h9M17 7h3M15 5v4M4 17h3M11 17h9M9 15v4",
  capture: "M12 5v14M5 12h14",
  more: "M5 12h.01M12 12h.01M19 12h.01",
  menu: "M4 6h16v12H4zM9 6v12",
} as const;

export type Shape = keyof typeof SHAPES;

export function MenuIcon({ shape }: { shape: Shape }) {
  return (
    <svg className="menu-icon" viewBox="0 0 24 24" aria-hidden="true">
      <path d={SHAPES[shape]} />
    </svg>
  );
}
