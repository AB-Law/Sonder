/* Answering what AI found, and showing where it came from. Nothing is saved. */

/** Swaps an item for a short answer that can be taken back. */
function answer(button) {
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

/** Marks the sentence in the note that a quote came from. */
function show(id) {
  for (const line of document.querySelectorAll(".column p")) {
    line.classList.toggle("marked", line.id === id);
  }
  document.querySelector(`#${id}`).scrollIntoView({ block: "nearest" });
}

document.querySelector("#details").addEventListener("click", ({ target }) => {
  const choice = target.closest("[data-answer]");
  if (choice) answer(choice);
  const quote = target.closest("[data-source]");
  if (quote) show(quote.dataset.source);
});
