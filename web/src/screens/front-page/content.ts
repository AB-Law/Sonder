/** The words of the two lists. Remove `later` when the feature ships. */
export interface Item {
  title: string;
  text: string;
  /** Not built yet, and the page says so. */
  later?: true;
}

export const FEATURES: readonly Item[] = [
  {
    title: "Journal",
    text: "A page is waiting every day. Write one line or twenty.",
    later: true,
  },
  {
    title: "Spaces",
    text: "A room for a novel, a research topic or a trip, arranged your way.",
    later: true,
  },
  {
    title: "Connections",
    text: "People, places and ideas are linked for you, with the sentence behind each link.",
    later: true,
  },
  {
    title: "Ask your notes",
    text: "“What have I changed my mind about?” Answers cite your own words.",
    later: true,
  },
  {
    title: "Keyboard first",
    text: "Capture, search and move around without leaving the keys.",
    later: true,
  },
];

export const YOUR_COPY: readonly Item[] = [
  {
    title: "One account",
    text: "Yours. There is no Sonder server holding other people’s notes beside your own.",
  },
  {
    title: "A private journal",
    text: "Journal and Inbox text never goes to a cloud AI unless you turn that on.",
  },
  {
    title: "Yours to keep",
    text: "Export everything as Markdown or JSON whenever you like.",
    later: true,
  },
];
