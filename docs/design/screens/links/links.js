/* Typing @ opens the picker. Arrows choose, Enter links, Escape closes. */
const doc = document.querySelector("#doc");
const picker = document.querySelector("#picker");
const matches = document.querySelector("#matches");
const found = document.querySelector("#found");
const line = document.querySelector("#line");
const prompt = line.textContent;
const notes = [
  ["A walk by the canal", "Note"],
  ["The minister", "Person"],
  ["The Hidden Thames", "Book"],
  ["The Salt Road", "Idea"],
];
let chosen = 0;
let typed;

/** The words after the last @ before the cursor, or nothing. */
function query() {
  const { anchorNode, anchorOffset } = getSelection();
  if (!doc.contains(anchorNode) || anchorNode.nodeType !== Node.TEXT_NODE) return undefined;
  const match = /@([^@]{0,30})$/.exec(anchorNode.textContent.slice(0, anchorOffset));
  if (!match) return undefined;
  return { node: anchorNode, from: match.index, to: anchorOffset, words: match[1] };
}

function options(words) {
  const fitting = notes.filter(([name]) => name.toLowerCase().includes(words.toLowerCase()));
  const exact = fitting.some(([name]) => name.toLowerCase() === words.trim().toLowerCase());
  return words.trim() && !exact ? [...fitting, [words.trim(), "Create a new note"]] : fitting;
}

function close() {
  picker.hidden = true;
  doc.removeAttribute("aria-activedescendant");
}

function draw() {
  typed = query();
  if (!typed) return close();
  const list = options(typed.words);
  chosen = Math.min(chosen, Math.max(0, list.length - 1));
  matches.replaceChildren(
    ...list.map(([name, kind], index) => {
      const item = document.createElement("li");
      item.id = `match-${index}`;
      item.role = "option";
      item.setAttribute("aria-selected", String(index === chosen));
      item.dataset.name = name;
      item.append(name, document.createElement("small"));
      item.lastChild.textContent = kind;
      return item;
    }),
  );
  picker.hidden = list.length === 0;
  doc.setAttribute("aria-activedescendant", `match-${chosen}`);
  found.textContent = `${list.length} notes to link`;
}

function link(name) {
  const range = document.createRange();
  range.setStart(typed.node, typed.from);
  range.setEnd(typed.node, typed.to);
  range.deleteContents();
  const made = document.createElement("a");
  made.href = "#later";
  made.textContent = name;
  const space = document.createTextNode("\u00a0");
  range.insertNode(space);
  range.insertNode(made);
  getSelection().collapse(space, 1);
  close();
  found.textContent = `Linked to ${name}`;
}

doc.addEventListener("input", () => {
  chosen = 0;
  draw();
});
doc.addEventListener("keydown", (event) => {
  if (picker.hidden) return;
  const last = matches.children.length - 1;
  const step = { ArrowDown: 1, ArrowUp: -1 }[event.key];
  if (step) {
    chosen = Math.min(last, Math.max(0, chosen + step));
    draw();
  } else if (event.key === "Enter" || event.key === "Tab") link(matches.children[chosen].dataset.name);
  else if (event.key === "Escape") close();
  else return;
  event.preventDefault();
});
matches.addEventListener("mousedown", (event) => event.preventDefault());
matches.addEventListener("click", ({ target }) => link(target.closest("li").dataset.name));

document.querySelector("#type").addEventListener("change", ({ target }) => {
  const fields = {
    Idea: '<label>Status<select><option>Rough</option><option>Growing</option><option>Finished</option></select></label>',
    Book: '<label>Author<input class="field" /></label><label>Pages<input class="field" type="number" /></label><label>Finished on<input class="field" type="date" /></label>',
  };
  document.querySelector("#fields").innerHTML = fields[target.value] ?? "";
});

document.addEventListener("statechange", ({ detail }) => {
  line.textContent = detail === "picking" ? "This connects to @" : prompt;
  if (detail !== "picking") return close();
  doc.focus();
  getSelection().collapse(line.firstChild, line.textContent.length);
  chosen = 0;
  draw();
});

// A note that did not open has no details to show.
document.addEventListener("statechange", ({ detail }) => {
  if (detail === "failed") document.querySelector("#details").hidden = true;
});
