/* The made-up graphs the design shows. x and y are parts of the board, 0 to 100. */

/* Each type has letters of its own. The shape only helps, and may repeat. */
export const types = {
  Person: { short: "Pe", shape: "circle" },
  Place: { short: "Pl", shape: "square" },
  Book: { short: "Bo", shape: "diamond" },
  Idea: { short: "Id", shape: "hexagon" },
  Question: { short: "Qu", shape: "triangle" },
  "No type": { short: "", shape: "circle" },
};

const node = (id, name, type, x, y, more = {}) => ({ id, name, type, x, y, tags: [], ...more });
const find = (id, name, kind, x, y) => ({ id, name, type: kind, x, y, found: true, tags: [] });
const link = (from, to, label, more = {}) => ({ from, to, label, by: "you", ...more });

const item = {
  nodes: [
    node("rivers", "Why cities forget their rivers", "Idea", 46, 48, { centre: true, tags: ["water"] }),
    node("canal", "A walk by the canal", "No type", 19, 24, { tags: ["water"] }),
    node("map", "Old survey map", "Book", 74, 20, { tags: ["research"] }),
    node("roads", "Rivers under roads", "Idea", 68, 76, { tags: ["water"] }),
    node("jacobs", "Jane Jacobs", "Person", 16, 70, { tags: ["research"] }),
    node("fleet", "The Fleet", "Place", 87, 50),
    node("buried", "Who decided to bury it?", "Question", 42, 85),
    find("ada", "Ada Okafor", "person", 40, 14),
    find("forget", "Forgetting is a choice", "idea", 80, 90),
  ],
  links: [
    link("canal", "rivers", "causes", { sentence: "This walk is why I started asking what cities forget.", where: "A walk by the canal" }),
    link("rivers", "map", "based on", { by: "ai", sentence: "The old survey map marks streams where there are now parking lots.", where: "Why cities forget their rivers" }),
    link("roads", "rivers", "part of", { by: "ai", gone: true, where: "Rivers under roads" }),
    link("jacobs", "rivers", "relates to", {}),
    link("map", "fleet", "relates to", { sentence: "Sheet 4 shows the Fleet still open in 1746.", where: "Old survey map" }),
    link("rivers", "buried", "relates to", { by: "ai", sentence: "A city hides its water, and then forgets that it chose to.", where: "Why cities forget their rivers" }),
    link("ada", "rivers", "mentioned in", { by: "ai", join: true, sentence: "Ada Okafor says her grandmother still calls the market road “the river”.", where: "Why cities forget their rivers" }),
    link("forget", "roads", "mentioned in", { by: "ai", join: true, sentence: "Nobody remembers choosing the road over the water.", where: "Rivers under roads" }),
  ],
};

const space = {
  nodes: [
    node("maya", "Maya", "Person", 30, 34, { tags: ["main cast"] }),
    node("oren", "Oren", "Person", 68, 26, { tags: ["main cast"] }),
    node("harbour", "The harbour town", "Place", 48, 58),
    node("flood", "The night of the flood", "Idea", 76, 66),
    node("letter", "Who wrote the letter?", "Question", 20, 74),
    find("warden", "The harbour warden", "person", 50, 14),
  ],
  links: [
    link("maya", "harbour", "part of", { sentence: "Maya has never slept a night outside the harbour town.", where: "Maya" }),
    link("oren", "maya", "contradicts", { by: "ai", sentence: "Oren swears Maya was away the night of the flood.", where: "Oren" }),
    link("flood", "harbour", "causes", {}),
    link("letter", "maya", "relates to", { sentence: "The letter was addressed to Maya, in no hand she knew.", where: "Who wrote the letter?" }),
    link("warden", "oren", "mentioned in", { by: "ai", join: true, sentence: "Oren owes the harbour warden a favour.", where: "Oren" }),
  ],
};

const group = (id, name, count, x, y, more = {}) => ({ id, name, count, x, y, group: true, ...more });
const between = (from, to, count) => ({ from, to, label: `${count} links`, plain: true });

const everything = {
  nodes: [
    group("g-rivers", "Why cities forget their rivers", 64, 34, 34),
    group("g-allot", "Allotment year", 41, 72, 24),
    group("g-read", "The Hidden Thames", 27, 62, 68),
    group("g-story", "Harbour story", 38, 18, 74, { separate: true }),
    group("g-none", "Not linked yet", 112, 87, 72),
  ],
  links: [between("g-rivers", "g-allot", 6), between("g-rivers", "g-read", 14), between("g-allot", "g-read", 2)],
};

/* "Why cities forget their rivers" opened: its notes, with the other groups left closed. */
const opened = {
  nodes: [
    node("rivers", "Why cities forget their rivers", "Idea", 34, 40),
    node("canal", "A walk by the canal", "No type", 17, 22),
    node("map", "Old survey map", "Book", 47, 18),
    node("roads", "Rivers under roads", "Idea", 41, 68),
    node("jacobs", "Jane Jacobs", "Person", 15, 56),
    ...everything.nodes.slice(1),
  ],
  links: [
    ...item.links.slice(0, 4),
    between("map", "g-read", 9),
    between("roads", "g-read", 5),
    between("g-allot", "g-read", 2),
  ],
};

export const graphs = { item, space, everything, opened };
