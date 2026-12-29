/* "Show more" under the unfinished ideas. */
const button = document.querySelector("#more-ideas");

function show(all) {
  for (const row of document.querySelectorAll(".extra")) row.hidden = !all;
  button.textContent = all ? "Show fewer" : "Show more";
  button.setAttribute("aria-expanded", String(all));
}

button.addEventListener("click", () => show(button.getAttribute("aria-expanded") === "false"));
document.addEventListener("statechange", () => show(false));
