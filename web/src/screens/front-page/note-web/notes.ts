/** The example notes, their links and the stages of a year of writing. */

type Kind = "Journal" | "Idea" | "Book" | "Story" | "Topic";

/** Across and down, as percentages of the picture. */
export type Spot = readonly [number, number];

export interface Note {
  title: string;
  kind: Kind;
  /** The first stage the note appears in. */
  from: number;
  at: Spot;
  /** Left out when a phone has no room for the note. */
  phone?: Spot;
  quote: string;
}

export const NOTES: readonly Note[] = [
  {
    title: "A walk by the canal",
    kind: "Journal",
    from: 0,
    at: [50, 46],
    phone: [50, 44],
    quote: "I kept wondering what was here before the road.",
  },
  {
    title: "Where did the river go?",
    kind: "Idea",
    from: 1,
    at: [26, 26],
    phone: [24, 18],
    quote:
      "Is forgetting a choice, or what happens when nobody has to walk there?",
  },
  {
    title: "City of water",
    kind: "Book",
    from: 1,
    at: [74, 22],
    phone: [77, 20],
    quote: "Page 41: most of the streams were covered within one lifetime.",
  },
  {
    title: "Ambition",
    kind: "Topic",
    from: 2,
    at: [37, 74],
    phone: [22, 70],
    quote: "Is it mostly the fear of being ordinary?",
  },
  {
    title: "Chapter three",
    kind: "Story",
    from: 2,
    at: [63, 76],
    phone: [74, 74],
    quote: "He wanted the office more than the work.",
  },
  {
    title: "The old survey map",
    kind: "Book",
    from: 2,
    at: [89, 50],
    quote: "Six streams are marked. Two are left.",
  },
  {
    title: "Grandmother’s street",
    kind: "Journal",
    from: 3,
    at: [10, 48],
    quote: "She called it the river road. I never asked why.",
  },
  {
    title: "What maps leave out",
    kind: "Idea",
    from: 3,
    at: [50, 7],
    phone: [50, 3],
    quote: "A map is also a list of what someone chose to forget.",
  },
  {
    title: "The minister",
    kind: "Story",
    from: 3,
    at: [87, 88],
    phone: [48, 87],
    quote: "He signs the order to cover the last stream.",
  },
  {
    title: "On being remembered",
    kind: "Journal",
    from: 3,
    at: [13, 86],
    quote: "Maybe wanting to be remembered is the whole of it.",
  },
];

/** Pairs of places in NOTES. */
export const LINKS: readonly (readonly [number, number])[] = [
  [0, 1],
  [0, 2],
  [1, 2],
  [0, 3],
  [0, 4],
  [3, 4],
  [2, 5],
  [1, 6],
  [1, 7],
  [2, 7],
  [4, 8],
  [3, 9],
  [6, 9],
  [5, 8],
];

export const STAGES = [
  { name: "Day one", caption: "Day one. A single page." },
  { name: "A month", caption: "A month in, the same places return." },
  {
    name: "Six months",
    caption: "Six months in, themes you never named appear.",
  },
  { name: "A year", caption: "A year in, you can see how you think." },
] as const;

export const LAST_STAGE = STAGES.length - 1;
