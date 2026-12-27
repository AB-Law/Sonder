/* Boxes and named links around the open note. Nothing is saved. */
const boxes = [
  { name: "Why cities forget their rivers", x: 50, y: 48 },
  { name: "Rivers", x: 20, y: 16 },
  { name: "Old survey map", x: 78, y: 18 },
  { name: "A walk by the canal", x: 22, y: 82 },
  { name: "Urban memory", x: 78, y: 80 },
];
const links = [
  { from: 0, to: 1, kind: "about" },
  { from: 0, to: 2, kind: "uses" },
  { from: 0, to: 3, kind: "came from" },
  { from: 0, to: 4, kind: "relates to" },
];
const steps = { ArrowLeft: [-3, 0], ArrowRight: [3, 0], ArrowUp: [0, -3], ArrowDown: [0, 3] };

const board = document.querySelector("#board");
const list = document.querySelector("#links");
const help = document.querySelector("#help");
const connect = document.querySelector("#connect");
const asList = document.querySelector("#as-list");
const idea = document.querySelector("#idea");
const kind = document.querySelector("#kind");
let dragged = null;
let connecting = false;
let first = null;

const inside = (value) => Math.max(12, Math.min(88, value));

function drawLink({ from, to, kind: name }) {
  const [a, b] = [boxes[from], boxes[to]];
  const line = `<line x1="${a.x}%" y1="${a.y}%" x2="${b.x}%" y2="${b.y}%"/>`;
  const label = document.createElement("span");
  label.textContent = name;
  label.style.left = `${(a.x + b.x) / 2}%`;
  label.style.top = `${(a.y + b.y) / 2}%`;
  return { line, label };
}

function drawBox({ name, x, y }, id) {
  const button = document.createElement("button");
  button.type = "button";
  button.textContent = name;
  button.dataset.box = String(id);
  button.classList.toggle("picked", id === first);
  button.style.left = `${x}%`;
  button.style.top = `${y}%`;
  return button;
}

function drawRow({ from, to, kind: name }) {
  const row = document.createElement("li");
  const middle = document.createElement("span");
  middle.textContent = ` ${name} `;
  row.append(boxes[from].name, middle, boxes[to].name);
  return row;
}

function draw() {
  const drawn = links.map(drawLink);
  board.innerHTML = `<svg aria-hidden="true">${drawn.map(({ line }) => line).join("")}</svg>`;
  board.append(...drawn.map(({ label }) => label), ...boxes.map(drawBox));
  list.replaceChildren(...links.map(drawRow));
}

function move(id, x, y) {
  boxes[id].x = inside(x);
  boxes[id].y = inside(y);
  draw();
}

const boxOf = ({ target }) => {
  const button = target.closest("[data-box]");
  return button ? Number(button.dataset.box) : null;
};

function setConnecting(on) {
  connecting = on;
  first = null;
  connect.setAttribute("aria-pressed", String(on));
  help.textContent = on ? "Pick the first box." : "Drag a box, or move it with the arrow keys.";
  draw();
}

function pick(id) {
  if (first === null) {
    first = id;
    help.textContent = `Now pick what "${boxes[id].name}" ${kind.value}.`;
    draw();
  } else if (first !== id) {
    links.push({ from: first, to: id, kind: kind.value });
    setConnecting(false);
  }
}

board.addEventListener("pointerdown", (event) => {
  if (!connecting) dragged = boxOf(event);
});
addEventListener("pointermove", ({ clientX, clientY }) => {
  if (dragged === null) return;
  const area = board.getBoundingClientRect();
  move(dragged, ((clientX - area.left) / area.width) * 100, ((clientY - area.top) / area.height) * 100);
});
addEventListener("pointerup", () => (dragged = null));

board.addEventListener("click", (event) => {
  const id = boxOf(event);
  if (connecting && id !== null) pick(id);
});
board.addEventListener("keydown", (event) => {
  const step = steps[event.key];
  const id = boxOf(event);
  if (!step || id === null) return;
  event.preventDefault();
  move(id, boxes[id].x + step[0], boxes[id].y + step[1]);
  board.querySelector(`[data-box="${id}"]`).focus();
});

connect.addEventListener("click", () => setConnecting(!connecting));
asList.addEventListener("click", () => {
  const show = list.hidden;
  list.hidden = !show;
  board.hidden = show;
  asList.setAttribute("aria-pressed", String(show));
});

document.querySelector("#add").addEventListener("submit", (event) => {
  event.preventDefault();
  const name = idea.value.trim();
  if (!name) return;
  const turn = boxes.length * 2.4;
  boxes.push({ name, x: inside(50 + Math.cos(turn) * 34), y: inside(48 + Math.sin(turn) * 34) });
  links.push({ from: 0, to: boxes.length - 1, kind: kind.value });
  idea.value = "";
  draw();
});

draw();
