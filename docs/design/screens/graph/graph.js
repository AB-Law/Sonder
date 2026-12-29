/* Explore: one note, one space or everything. Nothing is saved. */
import { graphs, types } from "./data.js";
import { aiMark, draw, mark } from "./draw.js";

const page = document.body;
const $ = (id) => document.querySelector(`#${id}`);
const board = $("board");
const view = { graph: "item", list: false, found: false, search: "", type: "", tag: "", by: "" };

function shown() {
  const all = graphs[view.graph];
  const nodes = all.nodes.filter(
    (n) =>
      (!n.found || view.found) &&
      (!view.type || n.group || n.centre || n.type === view.type) &&
      (!view.tag || n.group || n.centre || n.tags.includes(view.tag)),
  );
  const ids = new Set(nodes.map((n) => n.id));
  const links = all.links.filter(
    (l) => ids.has(l.from) && ids.has(l.to) && (!view.by || l.join || l.by === view.by),
  );
  const linked = new Set(links.flatMap((l) => [l.from, l.to]));
  return { nodes: view.by ? nodes.filter((n) => n.centre || linked.has(n.id)) : nodes, links };
}

function panel(title, ...parts) {
  const heading = document.createElement("h2");
  heading.textContent = title;
  $("picked").replaceChildren(heading, ...parts);
  $("details").hidden = false;
}

const say = (words, className = "") => {
  const made = document.createElement("p");
  made.className = className;
  made.textContent = words;
  return made;
};
const action = (words, run) => {
  const made = document.createElement("button");
  made.type = "button";
  made.className = "tool lined";
  made.textContent = words;
  made.addEventListener("click", run ?? (() => {}));
  if (!run) made.dataset.later = "";
  return made;
};

function pickNode(node) {
  if (node.group) {
    if (node.id === "g-rivers") return show("opened");
    return panel(node.name, say(`${node.count} notes`), action("Open group"));
  }
  if (node.found) {
    const what = say(` Found ${node.type}. It has no note.`);
    what.prepend(aiMark());
    return panel(node.name, what, action("Make a note"), action("Reject"));
  }
  panel(node.name, say(node.type), action("Open note"), action("Explore from here"));
}

function pickLink(link, from, to) {
  if (link.plain) return panel(`${from.name} and ${to.name}`, say(link.label));
  const who = say(link.by === "ai" ? (link.join ? " AI found this." : " AI made this link.") : "You made this link.");
  if (link.by === "ai") who.prepend(aiMark());
  const source = link.sentence
    ? [say(`“${link.sentence}”`, "quote"), say(`In ${link.where}`), action("Open the sentence")]
    : [say(link.gone ? "The paragraph it came from has been removed." : "You made it on a map. It has no sentence.", "quote")];
  panel(`${from.name} ${link.label} ${to.name}`, who, ...source);
}

function listRows({ nodes, links }) {
  const names = new Map(nodes.map((n) => [n.id, n]));
  $("list").replaceChildren(
    ...nodes.map((node) => {
      const row = document.createElement("li");
      const head = action(node.name, () => pickNode(node));
      head.className = "text";
      const kind = node.group ? `${node.count} notes` : node.found ? `found ${node.type}` : node.type;
      const top = document.createElement("p");
      top.append(mark(node), head, ` ${kind} `, ...(node.found ? [aiMark()] : []));
      const under = document.createElement("ul");
      for (const l of links.filter((each) => each.from === node.id)) {
        const item = document.createElement("li");
        const words = action(`${l.label} ${names.get(l.to).name}`, () => pickLink(l, node, names.get(l.to)));
        words.className = "text";
        item.append(...(l.by === "ai" ? [aiMark(), " "] : []), words, l.by === "you" && !l.plain ? " · yours" : "");
        under.append(item);
      }
      row.append(top, under);
      return row;
    }),
  );
}

function render() {
  const graph = shown();
  const none = graph.nodes.filter((n) => !n.centre).length === 0;
  $("none").hidden = !none;
  $("list").hidden = !view.list;
  board.hidden = view.list;
  $("list-toggle").setAttribute("aria-pressed", String(view.list));
  if (view.list) listRows(graph);
  else draw(board, graph, { node: pickNode, link: pickLink });
  const narrowed = [view.type, view.tag, view.by].filter(Boolean).length;
  $("filter-count").textContent = narrowed ? ` (${narrowed})` : "";
  $("key").replaceChildren(
    ...Object.keys(types)
      .filter((type) => graph.nodes.some((n) => !n.group && !n.found && n.type === type))
      .map((type) => {
        const entry = document.createElement("span");
        entry.append(mark({ type }), ` ${type}`);
        return entry;
      }),
  );
}

const titles = {
  item: ["Explore", "Why cities forget their rivers"],
  space: ["Spaces / Harbour story", "Harbour story"],
  everything: ["Explore", "Everything"],
  opened: ["Explore / Everything", "Why cities forget their rivers"],
};

function show(graph) {
  view.graph = graph;
  const [path, name] = titles[graph];
  $("path").textContent = path;
  $("title").textContent = name;
  $("tabs").hidden = graph !== "space";
  $("close-group").hidden = graph !== "opened";
  $("details").hidden = true;
  render();
}

/* What each review state turns on. */
const states = {
  item: {},
  "item-list": { list: true },
  "your-link": { pick: 0 },
  "ai-link": { pick: 1 },
  "no-sentence": { pick: 3 },
  "paragraph-gone": { pick: 2 },
  "ai-found": { found: true },
  "see-more": {},
  filters: { open: true, by: "ai" },
  "no-matches": { search: "heron" },
  space: { graph: "space" },
  everything: { graph: "everything" },
  "opened-group": { graph: "opened" },
};

function enter(name) {
  const wanted = states[name];
  if (!wanted) return;
  Object.assign(view, { list: false, found: false, search: "", type: "", tag: "", by: "" }, wanted);
  $("found").checked = view.found;
  $("by").value = view.by;
  $("find").value = view.search;
  show(wanted.graph ?? "item");
  $("filters").hidden = !wanted.open;
  if (wanted.search) $("none").hidden = false;
  if (wanted.pick !== undefined) {
    const l = graphs.item.links[wanted.pick];
    const node = (id) => graphs.item.nodes.find((n) => n.id === id);
    pickLink(l, node(l.from), node(l.to));
  }
}

for (const id of ["type", "tag", "by"]) {
  $(id).addEventListener("change", ({ target }) => ((view[id] = target.value), render()));
}
$("found").addEventListener("change", ({ target }) => ((view.found = target.checked), render()));
$("clear").addEventListener("click", () => enter("item"));
$("list-toggle").addEventListener("click", () => ((view.list = !view.list), render()));
$("close-group").addEventListener("click", () => show("everything"));
$("find").addEventListener("change", ({ target }) => {
  const wanted = target.value.toLowerCase();
  const hit = [...board.querySelectorAll(".node")].find((n) => wanted && n.textContent.toLowerCase().includes(wanted));
  $("none").hidden = !wanted || Boolean(hit);
  hit?.focus();
});

let zoom = 1;
const scale = (to) => ((zoom = Math.min(2, Math.max(0.6, to))), (board.style.scale = zoom));
$("in").addEventListener("click", () => scale(zoom + 0.2));
$("out").addEventListener("click", () => scale(zoom - 0.2));
$("fit").addEventListener("click", () => scale(1));

/** An arrow key moves to the nearest dot that way. */
document.addEventListener("keydown", (event) => {
  if (event.target.closest("input, select, textarea")) return;
  const keys = { "+": "in", "=": "in", "-": "out", 0: "fit", l: "list-toggle", L: "list-toggle" };
  if (keys[event.key]) return $(keys[event.key]).click();
  const way = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[event.key];
  const from = event.target.closest(".node");
  if (!way || !from) return;
  event.preventDefault();
  const centre = (e) => ({ x: e.offsetLeft, y: e.offsetTop });
  const here = centre(from);
  const ahead = [...board.querySelectorAll(".node")]
    .map((e) => ({ e, dx: centre(e).x - here.x, dy: centre(e).y - here.y }))
    .map((c) => ({ ...c, along: c.dx * way[0] + c.dy * way[1], across: Math.abs(c.dx * way[1] - c.dy * way[0]) }))
    .filter((c) => c.along > 0)
    .sort((a, b) => a.along + 2 * a.across - (b.along + 2 * b.across));
  ahead[0]?.e.focus();
});

document.addEventListener("statechange", ({ detail }) => enter(detail));
/* Also when the side panel opens or closes. */
new ResizeObserver(() => render()).observe(document.querySelector(".stage"));
document.fonts.ready.then(() => enter(page.parentElement.dataset.state ?? "item"));
