/* Choosing which version to keep. */
const sides = document.querySelector(".sides");
const switches = document.querySelectorAll("[data-show]");

for (const button of switches) {
  button.addEventListener("click", () => {
    sides.dataset.showing = button.dataset.show;
    for (const other of switches) other.setAttribute("aria-pressed", String(other === button));
  });
}

document.addEventListener("click", ({ target }) => {
  const keep = target.closest("[data-keep]");
  if (!keep || document.documentElement.dataset.state === "offline") return;
  document.querySelector("#kept").textContent = `Kept the version from ${keep.dataset.keep}`;
  for (const part of document.querySelectorAll("[data-when]")) {
    part.hidden = !part.dataset.when.split(" ").includes("chosen");
  }
});

document.addEventListener("statechange", ({ detail }) => {
  for (const button of document.querySelectorAll("[data-keep]")) button.disabled = detail === "offline";
});
