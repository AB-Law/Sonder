/* Views, topics and labels on the writing screen. */
import { setOpen } from "../../shared/shell.js";

const page = document.querySelector(".page");
const views = document.querySelectorAll("#views button");
const doc = document.querySelector("#doc");
const title = document.querySelector("#title");
const tags = document.querySelector("#tags");
const tag = document.querySelector("#tag");
const example = { title: title.textContent, text: doc.innerHTML };

function show(view) {
  page.dataset.view = view;
  for (const button of views) {
    button.setAttribute("aria-pressed", String(button.dataset.view === view));
  }
}

for (const button of views) {
  button.addEventListener("click", () => {
    show(button.dataset.view);
    // Two halves need the width. Details can still be opened again.
    if (button.dataset.view === "split") setOpen("details", false);
  });
}
show("write");

/** "#water" becomes a label, which can be removed. Other words become a topic. */
function makeTag(words) {
  const isLabel = words.startsWith("#");
  const made = document.createElement(isLabel ? "button" : "a");
  made.textContent = isLabel ? `${words} ×` : words;
  if (isLabel) {
    made.type = "button";
    made.setAttribute("aria-label", `Remove label ${words.slice(1)}`);
  } else {
    made.className = "topic";
    made.href = "#later";
  }
  return made;
}

tag.addEventListener("keydown", (event) => {
  const words = tag.value.trim();
  if (event.key !== "Enter" || !words) return;
  event.preventDefault();
  tag.before(makeTag(words));
  tag.value = "";
});

tags.addEventListener("click", ({ target }) => {
  if (target.closest("button")) {
    target.remove();
    tag.focus();
  }
});

document.addEventListener("statechange", ({ detail }) => {
  const empty = detail === "empty";
  title.textContent = empty ? "Untitled" : example.title;
  doc.innerHTML = empty ? "" : example.text;
  doc.dispatchEvent(new Event("filled"));
});
