/* Adding, moving and removing events without dragging, and refusing circles. */
const find = (id) => document.querySelector(`#${id}`);
const [dialog, form, events, name, date, side, anchor, words, note, error, remove] = [
  "event", "form", "events", "name", "date", "side", "anchor", "words", "note", "error", "remove",
].map(find);
/** Who each undated event is placed after or before. Dated events have no entry. */
const placed = new Map([["march", ["after", "coup"]], ["gate", ["after", "march"]]]);
/** A spare row to copy, kept even when every event has been removed. */
const blank = events.firstElementChild.cloneNode(true);
let editing = null;
let added = 0;

const row = (id) => events.querySelector(`[data-id="${id}"]`);
const title = (id) => row(id).querySelector("h2").textContent;
const kind = () => form.elements.kind.value;

function showKind() {
  for (const part of form.querySelectorAll("[data-kind]")) {
    part.hidden = part.dataset.kind !== (kind() === "date" ? "date" : "place");
  }
  date.required = kind() === "date";
}

/** The chain from an event back to `start`, or nothing if it never gets there. */
function circle(from, start) {
  for (let id = from; id; id = placed.get(id)?.[1]) if (id === start) return true;
  return false;
}

function open(id) {
  editing = id;
  form.reset();
  error.hidden = true;
  remove.hidden = !id;
  find("event-name").textContent = id ? `When “${title(id)}” happens` : "Add event";
  const others = [...events.children].filter((item) => item.dataset.id !== id);
  anchor.replaceChildren(...others.map((item) => new Option(title(item.dataset.id), item.dataset.id)));
  if (id) {
    name.value = title(id);
    const [where, other] = placed.get(id) ?? [];
    form.elements.kind.value = other ? "place" : "date";
    const shown = row(id).querySelector(".when").textContent.replace(/[“”]/g, "");
    if (other) [side.value, anchor.value, words.value] = [where, other, shown];
    else date.value = shown;
  }
  showKind();
  dialog.showModal();
}

/** An item in the list made from what was typed. No date is ever filled in. */
function write(id) {
  const item = row(id) ?? blank.cloneNode(true);
  item.dataset.id = id;
  item.querySelector(".label")?.remove();
  item.querySelector("h2").textContent = name.value;
  item.querySelector("[data-change] .unseen").textContent = ` when ${name.value} happens`;
  const when = item.querySelector(".when");
  const meta = item.querySelector(".meta");
  if (kind() === "date") {
    placed.delete(id);
    when.textContent = date.value;
    meta.textContent = note.value;
  } else {
    placed.set(id, [side.value, anchor.value]);
    const relation = `${side.selectedOptions[0].text} ${title(anchor.value)}`;
    when.textContent = words.value ? `“${words.value}”` : relation;
    meta.textContent = [`${relation} · no date`, note.value].filter(Boolean).join(" · ");
  }
  when.classList.toggle("told", kind() !== "date");
  return item;
}

/** Events placed by this one move with it. */
function follow(anchorId) {
  for (const [id, [where, other]] of placed) {
    if (other !== anchorId) continue;
    row(anchorId)[where](row(id));
    follow(id);
  }
}

form.addEventListener("submit", (submitted) => {
  const id = editing ?? `new-${++added}`;
  if (kind() === "place" && circle(anchor.value, id)) {
    submitted.preventDefault();
    error.textContent = `That makes a circle: “${title(anchor.value)}” is already placed by way of “${title(id)}”.`;
    error.hidden = false;
    return;
  }
  const item = write(id);
  if (kind() === "place") row(anchor.value)[side.value](item);
  else if (!editing) events.append(item);
  follow(id);
});

remove.addEventListener("click", () => {
  const held = [...placed].find(([, [, other]]) => other === editing);
  if (held) {
    error.textContent = `Move “${title(held[0])}” first: it is placed by this event.`;
    error.hidden = false;
    return;
  }
  placed.delete(editing);
  row(editing).remove();
  dialog.close();
});

find("cancel").addEventListener("click", () => dialog.close());
find("add").addEventListener("click", () => open(null));
document.querySelector("[data-add]").addEventListener("click", () => open(null));
events.addEventListener("click", ({ target }) => {
  const button = target.closest("[data-change]");
  if (button) open(button.closest("li").dataset.id);
});
form.addEventListener("change", showKind);

document.addEventListener("statechange", ({ detail }) => {
  if (dialog.open) dialog.close();
  for (const button of document.querySelectorAll("[data-write], [data-change]")) {
    button.disabled = detail === "offline";
  }
  if (detail === "adding") open(null);
  if (detail === "circular") {
    open("coup");
    form.elements.kind.value = "place";
    [side.value, anchor.value] = ["after", "march"];
    showKind();
    form.requestSubmit();
  }
});
