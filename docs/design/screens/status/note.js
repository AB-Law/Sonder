/* One note's status, and what can be done about a possible contradiction. */
const find = (selector) => document.querySelector(selector);
const [status, meaning, clash, settled] = ["#status", "#meaning", ".clash", "#settled"].map(find);
const meanings = {
  draft: "Still being tried out. Not checked for contradictions.",
  canon: "Part of the story. Checked against other canon notes.",
  discarded: "Set aside and kept. Not checked for contradictions.",
};

const explain = () => (meaning.textContent = meanings[status.value]);

function settle(message) {
  clash.hidden = true;
  settled.hidden = false;
  settled.querySelector("span").textContent = message;
  explain();
}

status.addEventListener("change", () => {
  explain();
  if (status.value !== "canon") clash.hidden = true;
});
find("#dismiss").addEventListener("click", () => settle("Dismissed. Sonder will not ask about these two lines again."));
find("#to-draft").addEventListener("click", () => {
  status.value = "draft";
  settle("This note is now a draft.");
});
find("#undo").addEventListener("click", () => {
  status.value = "canon";
  clash.hidden = false;
  settled.hidden = true;
  explain();
});

document.addEventListener("statechange", ({ detail }) => {
  status.value = detail === "draft" || detail === "discarded" ? detail : "canon";
  settled.hidden = true;
  explain();
});
