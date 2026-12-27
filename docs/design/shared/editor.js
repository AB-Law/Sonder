/* The toolbar. The app will use TipTap; this copy uses the browser's own editing. */
import { icon } from "./shell.js";

const doc = document.querySelector(".doc");
const bar = document.querySelector(".toolbar");

const selects = [
  { name: "Font", options: { "var(--writing)": "Newsreader", "var(--ui)": "Inter", "ui-monospace, monospace": "Monospace" } },
  { name: "Text size", options: { "20px": "Normal", "17px": "Small", "24px": "Large" } },
  { name: "Paragraph style", options: { p: "Text", h2: "Heading", h3: "Subheading", blockquote: "Quote" } },
];

const checks = '<ul class="checks"><li><input type="checkbox" aria-label="Done">To do</li></ul>';
const picture = '<p class="picture">Drop an image here</p><p><br></p>';
const table = "<table><tr><td>River</td><td>Covered in</td></tr><tr><td><br></td><td><br></td></tr></table><p><br></p>";

// name, what the button shows, browser command, value
const groups = [
  [
    ["Bold (Ctrl B)", "<b>B</b>", "bold"],
    ["Italic (Ctrl I)", "<i>I</i>", "italic"],
    ["Underline (Ctrl U)", "<u>U</u>", "underline"],
    ["Strikethrough", "<s>S</s>", "strikeThrough"],
    ["Highlight", "<mark>A</mark>", "insertHTML", () => `<mark>${getSelection()}</mark>`],
  ],
  [
    ["Bulleted list", icon("bullets"), "insertUnorderedList"],
    ["Numbered list", icon("numbers"), "insertOrderedList"],
    ["Check list", icon("checks"), "insertHTML", () => checks],
  ],
  [
    ["Centre", icon("centre"), "justifyCenter"],
    ["Divider", icon("divider"), "insertHorizontalRule"],
    ["Image", icon("image"), "insertHTML", () => picture],
    ["Table", icon("table"), "insertHTML", () => table],
  ],
];

const buttons = groups.flat();

bar.innerHTML = [
  ...selects.map(({ name, options }) => {
    const list = Object.entries(options).map(([value, label]) => `<option value="${value}">${label}</option>`);
    return `<select aria-label="${name}">${list.join("")}</select>`;
  }),
  ...groups.map((group) => {
    const tools = group.map(([name, face]) => `<button type="button" class="tool" title="${name}" aria-label="${name}">${face}</button>`);
    return `<hr aria-hidden="true">${tools.join("")}`;
  }),
].join("");

const [font, size, style] = bar.querySelectorAll("select");
font.addEventListener("change", () => (doc.style.fontFamily = font.value));
size.addEventListener("change", () => (doc.style.fontSize = size.value));
style.addEventListener("change", () => {
  doc.focus();
  document.execCommand("formatBlock", false, style.value);
});

bar.querySelectorAll("button").forEach((button, index) => {
  const [, , command, value] = buttons[index];
  // Keeps the selected words selected while the button is pressed.
  button.addEventListener("mousedown", (event) => event.preventDefault());
  button.addEventListener("click", () => {
    doc.focus();
    document.execCommand(command, false, value?.());
  });
});

function showHint() {
  doc.classList.toggle("blank", doc.textContent.trim() === "" && !doc.querySelector("li, table, hr"));
}

doc.addEventListener("input", showHint);
doc.addEventListener("filled", showHint);
showHint();
