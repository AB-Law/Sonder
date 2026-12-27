/* Example days. Moving between them works; nothing is saved. */
const YEAR = 2026;
const MONTH = 11; // December, counted from 0
const TODAY = 27;

const pages = {
  27: `<p>Long walk this evening. I kept thinking about <a href="../writing/writing.html">the river under the market road</a>, and whether anyone who shops there knows.</p>
    <p>The minister in chapter three would know. He would have signed the order.</p>
    <ul class="checks"><li><input type="checkbox" aria-label="Done" checked>Return the library book</li><li><input type="checkbox" aria-label="Done">Ask about the survey map</li></ul>`,
  26: "<p>Slow morning, two cups of tea, no plans. Read forty pages without looking up.</p>",
  25: "<p>Everyone at the table talking at once. I want to remember that noise.</p>",
  23: "<p>Started the map again. Third time. This one might hold.</p>",
};
const written = new Set([1, 2, 4, 7, 8, 9, 12, 15, 16, 18, ...Object.keys(pages).map(Number)]);

const doc = document.querySelector("#doc");
const week = document.querySelector("#week");
const month = document.querySelector("#month");
const next = document.querySelector("#next");
const previous = document.querySelector("#previous");
const toToday = document.querySelector("#to-today");
let day = TODAY;

const dateOf = (number) => new Date(YEAR, MONTH, number);
const say = (number, options) => dateOf(number).toLocaleDateString("en-GB", options);
const full = (number) => `${say(number, { weekday: "long" })}, ${say(number, { day: "numeric", month: "long" })}`;

function dayButton(number, face, name) {
  const mark = written.has(number) ? "written" : "";
  const label = `${name}${mark ? ", has writing" : ""}`;
  return `<button type="button" class="${mark}" data-day="${number}" aria-label="${label}"
    ${number === day ? 'aria-current="date"' : ""} ${number > TODAY ? "disabled" : ""}>${face}</button>`;
}

/** Monday first. */
const weekday = (number) => (dateOf(number).getDay() + 6) % 7;

function drawWeek() {
  const monday = Math.max(1, day - weekday(day));
  const days = Array.from({ length: 7 }, (_, index) => monday + index);
  week.innerHTML = days
    .map((number) => {
      const short = say(number, { weekday: "short" });
      const face = `${short} <strong>${dateOf(number).getDate()}</strong>`;
      return dayButton(number, face, `${short} ${say(number, { day: "numeric", month: "long" })}`);
    })
    .join("");
}

function drawMonth() {
  const names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"].map((name) => `<abbr title="${name}">${name[0]}</abbr>`);
  const gaps = "<span></span>".repeat(weekday(1));
  const days = Array.from({ length: 31 }, (_, index) => dayButton(index + 1, String(index + 1), full(index + 1)));
  month.innerHTML = `<strong>December ${YEAR}</strong>${names.join("")}${gaps}${days.join("")}`;
}

function open(number, blank = false) {
  day = number;
  document.querySelector("#date").textContent = full(number);
  doc.innerHTML = blank ? "" : (pages[number] ?? "");
  doc.dispatchEvent(new Event("filled"));
  next.disabled = number === TODAY;
  previous.disabled = number === 1;
  toToday.hidden = number === TODAY;
  drawWeek();
  drawMonth();
}

document.addEventListener("click", ({ target }) => {
  const button = target.closest("[data-day]");
  if (!button) return;
  open(Number(button.dataset.day));
  if (!month.hidden) document.querySelector('[data-opens="month"]').click();
});
previous.addEventListener("click", () => open(day - 1));
next.addEventListener("click", () => open(day + 1));
toToday.addEventListener("click", () => open(TODAY));

document.addEventListener("keydown", ({ key, target }) => {
  if (target.closest("[contenteditable], input, select")) return;
  if (key === "[" && day > 1) open(day - 1);
  if (key === "]" && day < TODAY) open(day + 1);
});

document.addEventListener("statechange", ({ detail }) => open(TODAY, detail === "empty"));
