/**
 * What the daily page needs from the editor. The editor belongs to the writing
 * screen, so it is handed in rather than imported by another screen.
 */
import type { Version } from "../api/client";

export interface DayEditorProps {
  noteId: string;
  versionId: string;
  content: Version["content"];
  /** Where "Saved" shows, in the screen's header. */
  statusSlot: HTMLElement;
  /** Where the toolbar goes, above the scrolling page. */
  toolbarSlot: HTMLElement;
  toolbarOpen: boolean;
  onOpenToolbar: () => void;
  /** After each save, says whether the page has any words. */
  onStored: (words: boolean) => void;
}
