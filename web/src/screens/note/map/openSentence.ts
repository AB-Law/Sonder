/** Goes to the sentence a link came from. */
import { openNote } from "../../../shared/noteAddress";
import { openView } from "../../../shared/viewAddress";
import { showParagraph } from "../showParagraph";
import type { MapLink } from "./links";

export function openSentence(each: MapLink, passageId: string): void {
  const { from_note_id } = each.link;
  if (each.incoming) {
    openNote(from_note_id, passageId);
    return;
  }
  // Beside the map the text is on screen already; otherwise it is hidden.
  if (window.location.hash !== "#split") {
    openView(from_note_id, "write");
  }
  showParagraph(passageId);
}
