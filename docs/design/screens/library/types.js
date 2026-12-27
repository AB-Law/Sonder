/* Making a type and adding fields to it. */
import { announce } from "../../shared/shell.js";

const find = (id) => document.querySelector(`#${id}`);
const [types, typeForm, fieldForm, kind] = ["types", "type-form", "field-form", "kind"].map(find);
let adding;

function makeType(name) {
  const section = document.createElement("section");
  section.className = "type";
  section.innerHTML = `<h2></h2><ul></ul><button class="tool lined add-field" type="button">+ Add a field</button>`;
  section.querySelector("h2").textContent = name;
  types.append(section);
  types.hidden = false;
  document.querySelector('.nothing[data-when="empty"]').hidden = true;
}

function addField(name, description) {
  const row = document.createElement("li");
  row.append(document.createElement("span"), document.createElement("span"));
  row.firstChild.textContent = name;
  row.lastChild.textContent = description;
  row.lastChild.className = "meta";
  adding.querySelector("ul").append(row);
}

/** Runs `save` when a form is closed with its main button, then empties it. */
function onSave(dialog, save) {
  dialog.addEventListener("close", () => {
    if (dialog.returnValue === "save") save();
    dialog.returnValue = "";
    dialog.querySelector("form").reset();
    find("choices-row").hidden = true;
  });
}

onSave(typeForm, () => {
  const name = find("name").value.trim();
  if (name) makeType(name);
});

onSave(fieldForm, () => {
  const name = find("field").value.trim();
  const choices = find("choices").value.trim();
  if (!name || (kind.value === "Choice" && !choices)) return announce("A field needs a name, and a choice needs choices.");
  addField(name, kind.value === "Choice" ? `Choice: ${choices}` : kind.value);
});

kind.addEventListener("change", () => (find("choices-row").hidden = kind.value !== "Choice"));
find("new-type").addEventListener("click", () => typeForm.showModal());
document.addEventListener("click", ({ target }) => {
  if (!target.closest(".add-field")) return;
  adding = target.closest(".type");
  fieldForm.showModal();
});
