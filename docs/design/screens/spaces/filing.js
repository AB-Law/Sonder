/* The Space part of a note's details. */
import { setOpen } from "../../shared/shell.js";

const find = (id) => document.querySelector(`#${id}`);
const [chips, none, only, adder, addTo, moving] = ["chips", "none", "only", "adder", "add-to", "moving"].map(find);
const suggestion = document.querySelector(".suggestion");
let joined = [];
let separate = false;

function draw() {
  chips.innerHTML = joined
    .map((name) => `<li><button type="button" data-name="${name}" aria-label="Remove from ${name}">${name} ×</button></li>`)
    .join("");
  none.hidden = joined.length > 0 || document.documentElement.dataset.state === "not-sure";
  only.hidden = !separate;
  adder.hidden = separate;
  if (joined.length) suggestion.hidden = true;
}

function join(name) {
  if (!joined.includes(name)) joined.push(name);
  draw();
}

addTo.addEventListener("change", () => {
  if (addTo.value === "separate" && joined.length) moving.showModal();
  else if (addTo.value === "separate") {
    separate = true;
    join("The Salt Road");
  } else if (addTo.value) join(addTo.value);
  addTo.value = "";
});
moving.addEventListener("close", () => {
  if (moving.returnValue === "move") {
    joined = ["The Salt Road"];
    separate = true;
    draw();
  }
  moving.returnValue = "";
});
moving.querySelector("[data-cancel]").addEventListener("click", () => moving.close());
chips.addEventListener("click", ({ target }) => {
  if (!target.dataset.name) return;
  joined = joined.filter((name) => name !== target.dataset.name);
  separate = false;
  draw();
});
find("accept").addEventListener("click", () => join("City research"));
find("dismiss").addEventListener("click", () => (suggestion.hidden = true));

function show(state) {
  moving.close();
  separate = state === "kept-separate";
  joined = separate ? ["The Salt Road"] : ["in-a-space", "move"].includes(state) ? ["City research"] : [];
  find("title").textContent = separate ? "The night the order was signed" : "Why cities forget their rivers";
  find("text").innerHTML = separate
    ? "<p>The minister did not read it. Maya is sure of that, because the seal was still warm when the page was turned.</p>"
    : "<p>Most cities were founded because of water, and then spent a century hiding it. Rivers get covered, renamed or turned into drains.</p><p>The old survey map marks streams where there are now parking lots.</p>";
  draw();
  // On a phone the details are a sheet: open it, so the space row can be seen.
  setOpen("details", true);
  if (state === "move") moving.showModal();
}

document.addEventListener("statechange", ({ detail }) => show(detail));
show(document.documentElement.dataset.state);
