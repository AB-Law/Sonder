/* The review page: shows one design at a time and passes your choices to it. */
const find = (id) => document.querySelector(`#${id}`);
const [frame, screen, state, theme, menu, size] = ["frame", "screen", "state", "theme", "menu", "size"].map(find);
const appPages = ["today", "writing"];

function send() {
  const review = { theme: theme.value, menu: menu.value, state: state.value };
  document.documentElement.dataset.theme = theme.value;
  frame.classList.toggle("phone", size.value === "phone");
  frame.contentWindow.postMessage({ review }, "*");
}

/** "first-run" is shown as "First run". */
function readable(name) {
  const words = name.replaceAll("-", " ");
  return words[0].toUpperCase() + words.slice(1);
}

// Each design says which page it is, also after a link inside it was followed.
addEventListener("message", ({ source, data }) => {
  if (source !== frame.contentWindow || !data?.states) return;
  screen.value = data.page;
  state.replaceChildren(...data.states.map((name) => new Option(readable(name), name)));
  find("menu-choice").hidden = !appPages.includes(data.page);
  send();
});

screen.addEventListener("change", () => (frame.src = `${screen.value}.html`));
for (const choice of [state, theme, menu, size]) choice.addEventListener("change", send);
