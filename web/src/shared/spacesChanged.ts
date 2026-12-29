/** Tells other parts of a screen that a note joined or left a space. */
const CHANGED = "sonder:note-spaces";

export function announceSpacesChanged(): void {
  window.dispatchEvent(new Event(CHANGED));
}

/** Answers the way to stop listening. */
export function onSpacesChanged(listener: () => void): () => void {
  window.addEventListener(CHANGED, listener);
  return () => {
    window.removeEventListener(CHANGED, listener);
  };
}
