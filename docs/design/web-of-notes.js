/* Draws the example notes on the front page and grows them over a year. */

// at: place on a computer. phone: place on a phone, left out when there is no room.
const notes = [
  { title: "A walk by the canal", kind: "journal", from: 0, at: [50, 46], phone: [50, 44], quote: "I kept wondering what was here before the road." },
  { title: "Where did the river go?", kind: "idea", from: 1, at: [26, 26], phone: [24, 18], quote: "Is forgetting a choice, or what happens when nobody has to walk there?" },
  { title: "City of water", kind: "book", from: 1, at: [74, 22], phone: [77, 20], quote: "Page 41: most of the streams were covered within one lifetime." },
  { title: "Ambition", kind: "topic", from: 2, at: [37, 74], phone: [22, 70], quote: "Is it mostly the fear of being ordinary?" },
  { title: "Chapter three", kind: "story", from: 2, at: [63, 76], phone: [74, 74], quote: "He wanted the office more than the work." },
  { title: "The old survey map", kind: "book", from: 2, at: [89, 50], quote: "Six streams are marked. Two are left." },
  { title: "Grandmother’s street", kind: "journal", from: 3, at: [10, 48], quote: "She called it the river road. I never asked why." },
  { title: "What maps leave out", kind: "idea", from: 3, at: [50, 7], phone: [50, 3], quote: "A map is also a list of what someone chose to forget." },
  { title: "The minister", kind: "story", from: 3, at: [87, 88], phone: [48, 87], quote: "He signs the order to cover the last stream." },
  { title: "On being remembered", kind: "journal", from: 3, at: [13, 86], quote: "Maybe wanting to be remembered is the whole of it." },
];

const links = [[0, 1], [0, 2], [1, 2], [0, 3], [0, 4], [3, 4], [2, 5], [1, 6], [1, 7], [2, 7], [4, 8], [3, 9], [6, 9], [5, 8]];

const stages = [
  ["Day one", "Day one. A single page."],
  ["A month", "A month in, the same places return."],
  ["Six months", "Six months in, themes you never named appear."],
  ["A year", "A year in, you can see how you think."],
];

const kinds = { journal: "Journal", idea: "Idea", book: "Book", story: "Story", topic: "Topic" };
const web = document.querySelector("#web");
const caption = document.querySelector("#caption");
const pause = document.querySelector("#pause");
const still = matchMedia("(prefers-reduced-motion: reduce)");
const phone = matchMedia("(max-width: 640px)");
let stage = stages.length - 1;
let chosen = null;
let timer = 0;

const place = (note) => (phone.matches ? note.phone : note.at);

function draw() {
  const lines = links.flatMap((pair, index) => {
    const [from, to] = pair.map((id) => place(notes[id]));
    if (!from || !to) return [];
    const ends = `data-link="${index}" x1="${from[0]}%" y1="${from[1]}%" x2="${to[0]}%" y2="${to[1]}%"`;
    const pulse = index % 3 === 0 ? `<line class="pulse" ${ends} />` : "";
    return `<line pathLength="1" ${ends} />${pulse}`;
  });
  const buttons = notes.flatMap(({ title, kind, ...note }, id) => {
    const spot = place(note);
    if (!spot) return [];
    return `<button type="button" class="${kind}" data-note="${id}" style="left:${spot[0]}%;top:${spot[1]}%">
      <strong>${title}</strong><small>${kinds[kind]}</small></button>`;
  });
  web.innerHTML = `<svg aria-hidden="true">${lines.join("")}</svg>${buttons.join("")}`;
}

function update() {
  for (const button of web.querySelectorAll("button")) {
    const id = Number(button.dataset.note);
    button.classList.toggle("shown", notes[id].from <= stage);
    button.setAttribute("aria-pressed", String(id === chosen));
  }
  for (const line of web.querySelectorAll("line")) {
    const pair = links[Number(line.dataset.link)];
    line.classList.toggle("shown", pair.every((id) => notes[id].from <= stage));
    line.classList.toggle("chosen", pair.includes(chosen));
  }
  document.querySelectorAll("#stages button").forEach((button, index) => {
    button.setAttribute("aria-pressed", String(index === stage));
  });
  caption.textContent = chosen === null ? stages[stage][1] : `“${notes[chosen].quote}”`;
}

function goTo(next) {
  stage = next;
  chosen = null;
  update();
}

function stopGrowing() {
  clearInterval(timer);
}

/** Plays day one to a year, once, when the web first comes into view. */
function grow() {
  goTo(0);
  timer = setInterval(() => {
    goTo(stage + 1);
    if (stage === stages.length - 1) stopGrowing();
  }, 1800);
}

document.querySelector("#stages").innerHTML = stages
  .map(([name]) => `<button type="button">${name}</button>`)
  .join("");

document.querySelectorAll("#stages button").forEach((button, index) => {
  button.addEventListener("click", () => {
    stopGrowing();
    goTo(index);
  });
});

web.addEventListener("click", ({ target }) => {
  const button = target.closest("button");
  if (!button) return;
  stopGrowing();
  const id = Number(button.dataset.note);
  chosen = chosen === id ? null : id;
  update();
});

pause.hidden = still.matches;
pause.addEventListener("click", () => {
  const paused = web.classList.toggle("paused");
  pause.textContent = paused ? "Play motion" : "Pause motion";
  if (paused) stopGrowing();
});

phone.addEventListener("change", () => {
  draw();
  update();
});

draw();
update();
if (!still.matches) {
  const watcher = new IntersectionObserver(
    ([entry]) => {
      if (!entry.isIntersecting) return;
      watcher.disconnect();
      grow();
    },
    { threshold: 0.4 },
  );
  watcher.observe(web);
}
