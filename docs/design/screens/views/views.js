/* Rejecting a view and opening its source. Nothing is saved. */
import { announce } from "../../shared/shell.js";

/** Swaps a view for a short answer that can be taken back. */
function reject(button) {
  const item = button.closest("li");
  const said = document.createElement("li");
  said.className = "answered";
  said.setAttribute("role", "status");
  said.append(`${button.dataset.answer} `);
  const undo = document.createElement("button");
  undo.type = "button";
  undo.className = "text";
  undo.textContent = "Undo";
  undo.addEventListener("click", () => {
    said.replaceWith(item);
    button.focus();
  });
  said.append(undo);
  item.replaceWith(said);
  undo.focus();
}

document.querySelector("#details").addEventListener("click", ({ target }) => {
  const choice = target.closest("[data-answer]");
  if (choice) reject(choice);
  const told = target.closest("[data-say]");
  if (told) announce(told.dataset.say);
  const quote = target.closest("[data-source]");
  if (quote) {
    const line = document.querySelector(`#${quote.dataset.source}`);
    line.classList.add("marked");
    line.scrollIntoView({ block: "nearest" });
  }
});
