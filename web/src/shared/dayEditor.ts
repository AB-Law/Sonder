/**
 * What the daily page needs from the editor. The editor belongs to the writing
 * screen, so it is handed in rather than imported by another screen.
 */
import type { Version } from "../api/client";

export interface DayEditorProps {
  noteId: string;
  /** The page's date in words, with its year. */
  day: string;
  versionId: string;
  content: Version["content"];
  /** Where "Saved" shows, in the screen's header. */
  statusSlot: HTMLElement;
  /** Where the toolbar goes, above the scrolling page. */
  toolbarSlot: HTMLElement;
  /** Where the "Details" button and its panel go, in the header. */
  detailsSlot: HTMLElement;
  /** Under the date, where it says who may read the page. */
  aboutSlot: HTMLElement;
  toolbarOpen: boolean;
  onOpenToolbar: () => void;
  /** After each save, says whether the page has any words. */
  onStored: (words: boolean) => void;
}
