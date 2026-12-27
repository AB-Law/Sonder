/**
 * A note has an address, /notes/<id>, so a reload shows the same note and the
 * browser's Back button leaves it.
 */
import { useMemo, useSyncExternalStore } from "react";

const NOTE_PATH = /^\/notes\/([0-9a-f-]{36})$/;
const CHANGED = "sonder:address";
const PARAGRAPH = "#paragraph-";

export interface NoteAddress {
  id: string;
  /** Made by "New note", so finding nothing stored is expected. */
  fresh: boolean;
}

export function goTo(path: string, state: "fresh" | null): void {
  window.history.pushState(state, "", path);
  window.dispatchEvent(new Event(CHANGED));
}

export function openNewNote(): void {
  goTo(`/notes/${crypto.randomUUID()}`, "fresh");
}

/** Where a note is, or one paragraph of it. */
export function notePath(id: string, paragraph?: string): string {
  return paragraph ? `/notes/${id}${PARAGRAPH}${paragraph}` : `/notes/${id}`;
}

export function openNote(id: string, paragraph?: string): void {
  goTo(notePath(id, paragraph), null);
}

/** The paragraph the address points at, if it points at one. */
export function askedParagraph(): string | null {
  const { hash } = window.location;
  return hash.startsWith(PARAGRAPH) ? hash.slice(PARAGRAPH.length) : null;
}

export function openHome(): void {
  goTo("/", null);
}

/** Calls `onChange` whenever the address moves, however it moved. */
export function onAddressChange(onChange: () => void): () => void {
  window.addEventListener("popstate", onChange);
  window.addEventListener("hashchange", onChange);
  window.addEventListener(CHANGED, onChange);
  return () => {
    window.removeEventListener("popstate", onChange);
    window.removeEventListener("hashchange", onChange);
    window.removeEventListener(CHANGED, onChange);
  };
}

function currentPath(): string {
  return window.location.pathname;
}

/** The note the address names, or null anywhere else. */
export function useNoteAddress(): NoteAddress | null {
  const path = useSyncExternalStore(onAddressChange, currentPath);
  return useMemo(() => {
    const id = NOTE_PATH.exec(path)?.[1];
    return id ? { id, fresh: window.history.state === "fresh" } : null;
  }, [path]);
}
