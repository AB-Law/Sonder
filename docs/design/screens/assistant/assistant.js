/* The model and world choices say what will happen before anything is sent. */
const find = (id) => document.querySelector(`#${id}`);
const [model, world, goes, go, question, form] = ["model", "world", "goes", "go", "question"]
  .map(find)
  .concat(document.querySelector(".ask"));

const places = {
  here: "▣ Stays on this computer. Private notes are included.",
  cloud: "☁ Your question goes to Anthropic. Private notes are left out.",
};

const say = () => (goes.textContent = places[model.value]);

function toState(name) {
  document.documentElement.dataset.state = name;
  for (const part of document.querySelectorAll("[data-when]")) {
    part.hidden = !part.dataset.when.split(" ").includes(name);
  }
  document.dispatchEvent(new CustomEvent("statechange", { detail: name }));
}

model.addEventListener("change", say);
world.addEventListener("change", () => toState("new-world"));
form.addEventListener("submit", (event) => {
  event.preventDefault();
  if (go.textContent === "Stop") toState("stopped");
  else toState(model.value === "cloud" ? "left-out" : "answer");
});
for (const link of document.querySelectorAll("[data-open-quote]")) {
  link.addEventListener("click", (event) => {
    event.preventDefault();
    toState("opened");
    document.querySelector(".found-here").focus();
  });
}
document.querySelector("[data-back]").addEventListener("click", (event) => {
  event.preventDefault();
  toState("answer");
});

document.addEventListener("statechange", ({ detail }) => {
  model.value = ["cloud", "left-out"].includes(detail) ? "cloud" : "here";
  model.disabled = detail === "cap";
  world.selectedIndex = detail === "new-world" ? 1 : 0;
  go.textContent = detail === "working" ? "Stop" : "Ask";
  go.setAttribute("aria-disabled", String(detail === "no-model"));
  go.disabled = detail === "no-model";
  question.value = detail === "start" ? "What have I written about ambition?" : "";
  say();
});
say();
