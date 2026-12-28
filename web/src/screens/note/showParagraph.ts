/** Asks the editor on this screen to go to one of its paragraphs. */
export const SHOW_PARAGRAPH = "sonder:show-paragraph";

export function showParagraph(id: string): void {
  window.dispatchEvent(new CustomEvent(SHOW_PARAGRAPH, { detail: id }));
}
