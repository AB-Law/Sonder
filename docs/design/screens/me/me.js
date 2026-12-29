/* Keep and Reject, each with Undo, and the New and Kept lists. */
const find = (id) => document.querySelector(`#${id}`);
const links = [...document.querySelectorAll(".link")];
const start = new Map(links.map((link) => [link, link.dataset.in]));

let view = "new";
let privateOff = false;
let last = null;

const said = {
  keep: "Kept. You can find it under Kept.",
  reject: "Rejected. It will not be suggested again.",
};

const nothing = {
  new: ["Nothing new", "New connections appear here as you write."],
  kept: ["Nothing kept yet", "Press Keep on a connection to hold on to it."],
};

/** Without AI on this computer, nothing new is made from private notes. */
const offered = (link) => !(privateOff && link.dataset.in === "new" && "private" in link.dataset);

const inList = (name) => links.filter((link) => link.dataset.in === name && offered(link));

function draw() {
  for (const link of links) link.hidden = link.dataset.in !== view || !offered(link);
  for (const button of document.querySelectorAll("[data-view]")) {
    button.setAttribute("aria-pressed", String(button.dataset.view === view));
  }
  find("new-count").textContent = inList("new").length;
  find("kept-count").textContent = inList("kept").length;
  find("nothing").hidden = inList(view).length > 0;
  [find("nothing-title").textContent, find("nothing-words").textContent] = nothing[view];
  find("last").hidden = !last;
}

function answer(link, act) {
  last = { link, was: link.dataset.in };
  link.dataset.in = act === "keep" ? "kept" : "gone";
  find("said").textContent = said[act];
  draw();
}

document.addEventListener("click", ({ target }) => {
  const button = target.closest("button");
  if (!button) return;
  if (button.dataset.act) answer(button.closest(".link"), button.dataset.act);
  if (button.dataset.view) {
    view = button.dataset.view;
    draw();
  }
  if (button.id === "undo" && last) {
    last.link.dataset.in = last.was;
    last = null;
    draw();
  }
});

document.addEventListener("statechange", ({ detail }) => {
  for (const [link, list] of start) link.dataset.in = list;
  privateOff = detail === "local-off";
  view = "new";
  last = null;
  draw();
});

draw();
