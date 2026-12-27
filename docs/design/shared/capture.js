/* Quick capture: save a thought to the Inbox without leaving the page. */
const form = `<dialog id="capture" aria-labelledby="capture-name">
  <form method="dialog">
    <h2 id="capture-name">Capture</h2>
    <label><span class="unseen">Your thought</span><textarea id="thought" placeholder="No title, no type. Just write it down."></textarea></label>
    <div class="actions">
      <small>Goes to the Inbox. No cloud AI reads it.</small>
      <button class="tool lined" type="button" data-cancel>Cancel</button>
      <button class="primary" value="save">Save</button>
    </div>
  </form>
</dialog>`;

export function addCapture({ announce }) {
  document.body.insertAdjacentHTML("beforeend", form);
  const dialog = document.querySelector("#capture");
  const thought = dialog.querySelector("#thought");

  function open() {
    if (!dialog.open) dialog.showModal();
    thought.focus();
  }

  function save() {
    const text = thought.value.trim();
    if (!text) return;
    thought.value = "";
    document.dispatchEvent(new CustomEvent("captured", { detail: text }));
    announce("Saved to the Inbox");
  }

  dialog.addEventListener("close", () => {
    if (dialog.returnValue === "save") save();
    dialog.returnValue = "";
  });
  thought.addEventListener("keydown", (event) => {
    if (event.key === "Enter" && (event.ctrlKey || event.metaKey)) dialog.close("save");
  });
  document.addEventListener("click", ({ target }) => {
    // Cancel is not a submit button, so Enter in a field saves instead.
    target.closest("[data-cancel]")?.closest("dialog").close("cancel");
    if (target.closest("[data-capture]")) open();
  });
  document.addEventListener("keydown", (event) => {
    const typing = event.target.closest("[contenteditable], input, textarea, select, dialog");
    const anywhere = event.code === "Space" && event.shiftKey && (event.ctrlKey || event.metaKey);
    if (anywhere || (!typing && event.key === "c" && !event.ctrlKey && !event.metaKey)) {
      event.preventDefault();
      open();
    }
  });
}
