/* Searching example notes by exact words, type and date. */
const find = (id) => document.querySelector(`#${id}`);
const [query, type, when, range, from, to] = ["query", "type", "when", "range", "from", "to"].map(find);
const [rows, count, nothing, clear] = ["rows", "count", "nothing", "clear"].map(find);
const TODAY = "2026-12-27";

const notes = [
  { title: "Why cities forget their rivers", type: "Idea", edited: "2026-12-27", text: "Most cities were founded because of water, and then spent a century hiding it.", href: "../links/links.html" },
  { title: "Thursday, 24 December", type: "Journal", edited: "2026-12-24", text: "Stood on the bridge and watched the water for a long time.", href: "../today/today.html" },
  { title: "Captured thought", type: "Inbox", edited: "2026-12-22", text: "The word for the sound of water under a road. Is there one?", href: "../inbox/inbox.html" },
  { title: "A walk by the canal", type: "Note", edited: "2026-12-06", text: "The smell of water, below the market.", href: "../writing/writing.html" },
  { title: "The minister", type: "Person", edited: "2026-11-18", text: "He signed the order that put the water under the road.", href: "../writing/writing.html" },
];

const daysAgo = (date) => (new Date(TODAY) - new Date(date)) / 86_400_000;
const day = (date) => new Date(date).toLocaleDateString("en-GB", { day: "numeric", month: "long" });

function inDates({ edited }) {
  if (when.value === "range") return (!from.value || edited >= from.value) && (!to.value || edited <= to.value);
  return !when.value || daysAgo(edited) < Number(when.value);
}

/** Puts the text into the element, with every match marked. */
function write(element, text, words) {
  const safe = words.replaceAll(/[.*+?^${}()|[\]\\]/g, "\\$&");
  for (const [index, part] of text.split(new RegExp(`(${safe})`, "i")).entries()) {
    const piece = index % 2 ? document.createElement("mark") : document.createTextNode("");
    piece.textContent = part;
    element.append(piece);
  }
}

function row(note, words) {
  const item = document.createElement("li");
  item.innerHTML = `<div class="words"><a></a><p></p></div><p class="meta"></p>`;
  const [title, text] = [item.querySelector("a"), item.querySelector(".words p")];
  title.href = note.href;
  write(title, note.title, words);
  write(text, note.text, words);
  item.querySelector(".meta").textContent = `${note.type} · ${day(note.edited)}`;
  return item;
}

function search() {
  const words = query.value.trim();
  const found = notes.filter(
    (note) =>
      words &&
      `${note.title} ${note.text}`.toLowerCase().includes(words.toLowerCase()) &&
      (!type.value || note.type === type.value) &&
      inDates(note),
  );
  rows.replaceChildren(...found.map((note) => row(note, words)));
  count.textContent = found.length === 1 ? "1 result" : `${found.length} results`;
  count.hidden = !words;
  nothing.hidden = !words || found.length > 0;
  range.hidden = when.value !== "range";
  clear.hidden = !type.value && !when.value;
}

for (const control of [query, type, when, from, to]) control.addEventListener("input", search);
query.addEventListener("input", () => {
  // Typing leaves the "start" picture and shows results.
  for (const part of document.querySelectorAll("[data-when]")) {
    part.hidden = !part.dataset.when.split(" ").includes(query.value.trim() ? "results" : "start");
  }
});
clear.addEventListener("click", () => {
  type.value = "";
  when.value = "";
  search();
});
document.addEventListener("statechange", ({ detail }) => {
  query.value = { start: "", none: "lighthouse" }[detail] ?? "water";
  query.disabled = detail === "offline";
  search();
});
search();
query.focus();
