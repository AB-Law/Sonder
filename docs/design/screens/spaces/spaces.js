/* Making a space: what each template adds, and whether it starts kept separate. */
const find = (id) => document.querySelector(`#${id}`);
const [dialog, name, separate, makes] = ["new-space", "name", "separate", "makes"].map(find);
const adds = {
  story: "Adds the types Character, Place, Plotline and Theme.",
  research: "Adds the types Question, Source and Claim.",
  blank: "Adds no types.",
};
const chosen = () => dialog.querySelector("[name=template]:checked").value;

function choose() {
  separate.checked = chosen() === "story";
  makes.textContent = adds[chosen()];
}

function open() {
  if (!dialog.open) dialog.showModal();
}

dialog.addEventListener("change", ({ target }) => target.name === "template" && choose());
dialog.addEventListener("close", () => {
  if (dialog.returnValue === "create") location.href = "overview.html";
  dialog.returnValue = "";
});
dialog.querySelector("[data-cancel]").addEventListener("click", () => dialog.close());
for (const button of document.querySelectorAll("[data-new]")) button.addEventListener("click", open);

document.addEventListener("statechange", ({ detail }) => {
  dialog.close();
  if (detail === "new-space") {
    name.value = "The Salt Road";
    open();
  }
});
choose();
if (document.documentElement.dataset.state === "new-space") open();
