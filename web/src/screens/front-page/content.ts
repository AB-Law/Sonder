/** The words of the two lists. Only what already works belongs here. */
export interface Item {
  title: string;
  text: string;
}

export const FEATURES: readonly Item[] = [
  {
    title: "Journal",
    text: "A page is waiting every day. Write one line or twenty.",
  },
  {
    title: "Spaces",
    text: "A room for a novel, a research topic or a trip, arranged your way.",
  },
  {
    title: "Connections",
    text: "People, places and ideas are linked for you, with the sentence behind each link.",
  },
  {
    title: "Ask your notes",
    text: "“What have I changed my mind about?” Answers cite your own words.",
  },
  {
    title: "Keyboard first",
    text: "Capture, search and move around without leaving the keys.",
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
  },
];
