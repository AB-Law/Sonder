/* Draws one graph on the board: dots as buttons, lines as SVG, in pixels. */
import { types } from "./data.js";

const el = (tag, className, words = "") => {
  const made = document.createElement(tag);
  made.className = className;
  made.textContent = words;
  return made;
};
const svg = (tag, attributes) => {
  const made = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [name, value] of Object.entries(attributes)) made.setAttribute(name, value);
  return made;
};

export const aiMark = () => el("span", "ai", "AI");
const kindOf = (node) => (node.found ? `found ${node.type}` : node.type);

export function mark(node) {
  if (node.group) return el("span", "mark count", String(node.count));
  if (node.found) return el("span", "mark hollow", node.type[0].toUpperCase());
  const { short, shape } = types[node.type];
  const made = el("span", `mark ${shape}`);
  made.append(el("span", "", short));
  return made;
}

function dot(node, pick) {
  const button = el("button", "node");
  button.type = "button";
  button.dataset.id = node.id;
  button.classList.toggle("centre", Boolean(node.centre));
  button.classList.toggle("find", Boolean(node.found));
  button.classList.toggle("separate", Boolean(node.separate));
  button.style.left = `${node.x}%`;
  button.style.top = `${node.y}%`;
  const name = el("span", "name", node.name);
  button.append(mark(node), name);
  if (node.found) button.append(aiMark());
  if (node.separate) button.append(el("small", "", "Separate space"));
  const kind = node.group ? `group of ${node.count} notes` : kindOf(node);
  button.setAttribute("aria-label", `${node.name}, ${kind}`);
  button.addEventListener("click", () => pick.node(node));
  return button;
}

function label(link, from, to, pick) {
  const button = el("button", "label");
  button.type = "button";
  if (link.by === "ai") button.append(aiMark(), " ");
  button.append(link.label);
  button.classList.toggle("by-ai", link.by === "ai");
  button.addEventListener("click", () => pick.link(link, from, to));
  return button;
}

/** Where a line leaves a dot or a box, so that its arrow head can be seen. */
function edge(from, to) {
  const dx = from.x - to.x;
  const dy = from.y - to.y;
  const length = Math.hypot(dx, dy) || 1;
  const reach = to.box
    ? Math.min((to.box.width / 2 + 4) / Math.abs(dx || 0.01), (to.box.height / 2 + 4) / Math.abs(dy || 0.01))
    : (to.node.group ? 36 : 21) / length;
  return { x: to.x + dx * reach, y: to.y + dy * reach };
}

export function draw(board, graph, pick) {
  const { width, height } = board.getBoundingClientRect();
  const dots = graph.nodes.map((n) => dot(n, pick));
  board.replaceChildren(...dots);
  const lines = svg("svg", { width, height, "aria-hidden": "true" });
  lines.innerHTML =
    '<defs><marker id="head" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="8" markerHeight="8" orient="auto-start-reverse"><path d="M0 0L8 4L0 8z"/></marker></defs>';
  const boxed = board.classList.contains("boxes");
  const at = new Map(
    graph.nodes.map((n, i) => {
      const box = boxed ? { width: dots[i].offsetWidth, height: dots[i].offsetHeight } : null;
      let x = (n.x / 100) * width;
      if (box) {
        /* A box near the side stays wholly on the board. */
        x = Math.min(width - box.width / 2, Math.max(box.width / 2, x));
        dots[i].style.left = `${x}px`;
      }
      return [n.id, { x, y: (n.y / 100) * height, node: n, box }];
    }),
  );
  const labels = [];
  for (const link of graph.links) {
    const a = at.get(link.from);
    const b = at.get(link.to);
    if (!a || !b) continue;
    const start = edge(b, a);
    const end = edge(a, b);
    const line = svg("line", { x1: start.x, y1: start.y, x2: end.x, y2: end.y });
    if (link.by === "ai") line.classList.add("by-ai");
    if (!link.plain && !link.join) line.setAttribute("marker-end", "url(#head)");
    lines.append(line);
    const words = label(link, a.node, b.node, pick);
    words.style.left = `${(start.x + end.x) / 2}px`;
    words.style.top = `${(start.y + end.y) / 2}px`;
    words.classList.toggle("near", Boolean(a.node.centre || b.node.centre));
    words.classList.toggle("join", Boolean(link.join));
    labels.push(words);
  }
  board.prepend(lines, ...labels);
}
