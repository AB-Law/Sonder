/* The made-up notes the privacy design shows. */
const idea = {
  path: "Library / Ideas",
  title: "Why cities forget their rivers",
  called: "this note",
  first: "Most cities were founded because of water, and then spent a century hiding it.",
  last: "The old survey map marks streams where there are now parking lots.",
  level: "cloud",
  usual: "cloud",
  why: "The usual rule for a note.",
};

const journal = {
  path: "Today",
  title: "Monday, 28 December",
  called: "this journal page",
  first: "Slept badly. The meeting went better than I feared, and I said less than I meant to.",
  last: "Tomorrow: ring home before nine.",
  level: "local",
  usual: "local",
  why: "The usual rule for a journal page.",
};

const inbox = {
  ...journal,
  path: "Inbox",
  title: "Call the plumber",
  called: "this thought",
  first: "Call the plumber about the slow drain, and ask what it cost last time.",
  last: "",
  why: "The usual rule for an Inbox thought. Once sorted, it follows the rule for notes.",
};

export const notes = { idea, journal, inbox };

export const stateNotes = {
  journal,
  inbox,
  "journal-allowed": { ...journal, level: "cloud", why: "You allowed it for this page." },
  "no-ai": { ...idea, level: "none", why: "You chose this." },
  "local-off": journal,
  "no-key": { ...idea, why: "The usual rule for a note." },
};
