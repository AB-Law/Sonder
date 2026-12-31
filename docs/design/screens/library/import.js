/* Moves between the steps of an import, so the design can be pressed through. */
const page = document.querySelector("main");

function show(state) {
  for (const part of page.querySelectorAll("[data-when]")) {
    part.hidden = !part.dataset.when.split(" ").includes(state);
  }
}

page.addEventListener("click", ({ target }) => {
  if (target.closest("#choose")) show("ready");
  const step = target.closest("[data-go]");
  if (step) show(step.dataset.go);
});

document.addEventListener("statechange", () => {
  document.querySelector("#allow").checked = false;
});
