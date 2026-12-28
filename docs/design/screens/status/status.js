/* The space's notes: filtering by status, and the two per-space switches. */
const find = (id) => document.querySelector(`#${id}`);
const [options, filter, labels, timeline] = ["options", "filter", "use-labels", "use-timeline"].map(find);

function draw() {
  const wanted = labels.checked ? filter.value : "";
  const rows = [...document.querySelectorAll(".rows li")];
  for (const row of rows) row.hidden = Boolean(wanted) && row.dataset.status !== wanted;
  find("none").hidden = rows.some((row) => !row.hidden);
  for (const part of document.querySelectorAll("[data-part]")) {
    part.hidden = !(part.dataset.part === "labels" ? labels : timeline).checked;
  }
}

find("open-options").addEventListener("click", () => options.showModal());
for (const control of [filter, labels, timeline]) control.addEventListener("change", draw);

document.addEventListener("statechange", ({ detail }) => {
  labels.checked = timeline.checked = detail !== "off";
  draw();
});
