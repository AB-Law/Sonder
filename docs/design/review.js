/*
 * Lets index.html change the theme, menu and state of the page it shows.
 * For reviewing the designs only: the app does not need it.
 */
const root = document.documentElement;

/** Shows the parts of the page that belong to one state, such as "offline". */
function showState(name) {
  root.dataset.state = name;
  for (const part of document.querySelectorAll("[data-when]")) {
    part.hidden = !part.dataset.when.split(" ").includes(name);
  }
  document.dispatchEvent(new CustomEvent("statechange", { detail: name }));
}

const states = (document.body.dataset.states ?? "normal").split(" ");

addEventListener("message", ({ source, data }) => {
  if (source !== parent || !data?.review) return;
  const { theme, menu, state } = data.review;
  if (theme) root.dataset.theme = theme;
  if (menu) root.dataset.menu = menu;
  if (states.includes(state)) showState(state);
});

showState(states[0]);
if (parent !== window) {
  parent.postMessage({ page: document.body.dataset.page, states }, "*");
}
