/* Adding and removing keys, retrying a job and saving the limit. */
import { announce } from "../../shared/shell.js";

const dialog = document.querySelector("#key-form");

document.addEventListener("click", ({ target }) => {
  const button = target.closest("button");
  if (!button) return;
  const { say, key, remove } = button.dataset;
  if (say) announce(say);
  if (remove) announce(`${remove} key removed. Jobs waiting for it are kept.`);
  if ("retry" in button.dataset) announce("Trying again.");
  if (key) {
    dialog.querySelector("h2").textContent = `${key} key`;
    dialog.showModal();
  }
  if ("cancel" in button.dataset) dialog.close();
});

dialog.addEventListener("close", () => {
  if (dialog.returnValue === "save") announce("Key saved. It works.");
  dialog.returnValue = "";
  dialog.querySelector("form").reset();
});

const finding = document.querySelector("#find-views");
finding.addEventListener("change", () => {
  announce(finding.checked ? "Finding your views is on." : "Finding your views is off.");
});
document.addEventListener("statechange", ({ detail }) => {
  finding.checked = detail !== "views-off";
});

document.querySelector("#cap").addEventListener("submit", (event) => {
  event.preventDefault();
  announce("Limit saved.");
});
