/* The cost for each model, and a question before anything is thrown away. */
import { announce } from "../../shared/shell.js";

const find = (selector) => document.querySelector(selector);
const dialog = find("#sure");

const sure = {
  cancel: ["Stop reading?", "What was read so far is thrown away. Today's results stay.", "Stop reading", "Stopped. Nothing changed."],
  accept: ["Use the new results?", "They replace today's results. This cannot be undone, but you can read everything again. Your notes and your answers stay.", "Use the new results", "You are using the new results."],
  discard: ["Keep today's results?", "The new results are thrown away. Reading again takes time, and money if you use a cloud AI.", "Throw away the new ones", "Kept today's results."],
};

let chosen;

function ask(name) {
  const [title, words, yes] = sure[name];
  find("#sure-name").textContent = title;
  find("#sure-words").textContent = words;
  find("#sure-yes").textContent = yes;
  chosen = name;
  dialog.showModal();
}

document.addEventListener("click", ({ target }) => {
  const button = target.closest("button");
  if (!button) return;
  const name = Object.keys(sure).find((key) => key in button.dataset);
  if (name) ask(name);
  if (button.dataset.say) announce(button.dataset.say);
});

dialog.addEventListener("close", () => {
  if (dialog.returnValue === "yes") announce(sure[chosen][3]);
  dialog.returnValue = "";
});

find("#model").addEventListener("change", ({ target }) => {
  for (const cost of document.querySelectorAll("[data-cost]")) {
    cost.hidden = cost.dataset.cost !== target.value;
  }
});
