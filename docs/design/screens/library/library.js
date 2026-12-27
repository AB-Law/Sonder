/* Filtering and ordering the list, and adding a collection. */
const find = (id) => document.querySelector(`#${id}`);
const [rows, none, type, label, order] = ["rows", "none", "type", "label", "order"].map(find);
const collections = find("collections");
const dialog = find("collection");
const recent = [...rows.children];
let collection = "";

const title = (row) => row.querySelector("a").textContent;

function draw() {
  const sorted = order.value === "title" ? [...recent].sort((a, b) => title(a).localeCompare(title(b))) : recent;
  for (const row of sorted) {
    const { dataset } = row;
    row.hidden = !(
      (!type.value || dataset.type === type.value) &&
      (!label.value || dataset.tags.split(" ").includes(label.value)) &&
      (!collection || dataset.collection === collection)
    );
    rows.append(row);
  }
  none.hidden = sorted.some((row) => !row.hidden);
}

function choose(name) {
  collection = name;
  for (const button of collections.querySelectorAll("[data-collection]")) {
    button.setAttribute("aria-pressed", String(button.dataset.collection === name));
  }
  draw();
}

collections.addEventListener("click", ({ target }) => {
  if (target.closest("#new-collection")) dialog.showModal();
  else if (target.dataset.collection !== undefined) choose(target.dataset.collection);
});

dialog.addEventListener("close", () => {
  const name = find("name").value.trim();
  if (dialog.returnValue === "save" && name) {
    const button = document.createElement("button");
    button.type = "button";
    button.dataset.collection = name;
    button.textContent = name;
    find("new-collection").before(button);
    choose(name);
  }
  dialog.returnValue = "";
  find("name").value = "";
});

find("clear").addEventListener("click", () => {
  type.value = "";
  label.value = "";
  choose("");
});
for (const select of [type, label, order]) select.addEventListener("change", draw);
