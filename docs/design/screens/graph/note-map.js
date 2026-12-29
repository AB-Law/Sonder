/* The note's own map: links out and in, and where each came from. */
import { graphs } from "./data.js";
import { aiMark, draw } from "./draw.js";

const $ = (id) => document.querySelector(`#${id}`);
const board = $("board");
/* One step only, so the other links of the Explore example are left out. */
const nodes = graphs.item.nodes.filter((n) => ["rivers", "canal", "map", "roads", "jacobs", "buried"].includes(n.id));
const ids = new Set(nodes.map((n) => n.id));
const links = graphs.item.links.filter((l) => ids.has(l.from) && ids.has(l.to));
const byId = (id) => nodes.find((n) => n.id === id);

const make = (tag, words = "", className = "") => {
  const made = document.createElement(tag);
  made.textContent = words;
  made.className = className;
  return made;
};

function pickLink(link) {
  const who = make("p", link.by === "ai" ? " AI made this link." : "You made this link.");
  if (link.by === "ai") who.prepend(aiMark());
  const source = link.sentence
    ? [make("p", `“${link.sentence}”`, "quote"), make("p", `In ${link.where}`), make("button", "Open the sentence", "tool lined")]
    : [make("p", link.gone ? "The paragraph it came from has been removed." : "You made it on a map. It has no sentence.", "quote")];
  const inText = link.sentence && link.by === "you";
  const end = inText ? make("p", "In the text: remove it there.") : make("button", "Remove link", "tool lined");
  $("picked").replaceChildren(make("h2", `${byId(link.from).name} ${link.label} ${byId(link.to).name}`), who, ...source, end);
  $("details").hidden = false;
}

function list() {
  const group = (title, wanted) => {
    const rows = make("ul", "", "rows");
    for (const link of links.filter(wanted)) {
      const row = make("li");
      const words = make("button", `${byId(link.from).name} ${link.label} ${byId(link.to).name}`, "text");
      words.addEventListener("click", () => pickLink(link));
      row.append(...(link.by === "ai" ? [aiMark(), " "] : []), words, link.by === "you" ? " · yours" : "");
      rows.append(row);
    }
    return [make("h2", title), rows];
  };
  $("list").replaceChildren(
    ...group("From this note", (l) => l.from === "rivers"),
    ...group("To this note", (l) => l.to === "rivers"),
  );
}

let asList = false;
function render() {
  board.parentElement.hidden = asList;
  $("list").hidden = !asList;
  $("list-toggle").setAttribute("aria-pressed", String(asList));
  if (asList) list();
  else draw(board, { nodes, links }, { node: () => {}, link: pickLink });
}

function enter(state) {
  asList = state === "list";
  $("details").hidden = true;
  render();
  if (state === "source") pickLink(links[1]);
  if (state === "no-source") pickLink(links[3]);
}

$("list-toggle").addEventListener("click", () => ((asList = !asList), render()));
document.addEventListener("statechange", ({ detail }) => enter(detail));
/* Also when the side panel opens or closes. */
new ResizeObserver(() => render()).observe(document.querySelector(".stage"));
document.fonts.ready.then(() => enter(document.documentElement.dataset.state ?? "map"));
