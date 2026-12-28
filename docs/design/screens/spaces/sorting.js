/* Choosing a space while sorting a captured thought. */
const find = (id) => document.querySelector(`#${id}`);
const [sorting, space, only] = ["sorting", "space", "only"].map(find);
const suggestion = document.querySelector(".suggestion");

const note = () => (only.hidden = space.value !== "separate");

space.addEventListener("change", note);
find("accept").addEventListener("click", () => {
  space.value = "separate";
  suggestion.hidden = true;
  note();
});
find("dismiss").addEventListener("click", () => (suggestion.hidden = true));
find("sort").addEventListener("click", () => sorting.showModal());
sorting.querySelector("[data-cancel]").addEventListener("click", () => sorting.close());

function show(state) {
  space.value = state === "kept-separate" ? "separate" : "";
  note();
  if (!sorting.open) sorting.showModal();
}

document.addEventListener("statechange", ({ detail }) => show(detail));
show(document.documentElement.dataset.state);
