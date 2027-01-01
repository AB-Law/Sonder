/** What a graph draws and lists, whichever screen it is on. See README.md. */
import type { FoundKind, LinkKind, Origin } from "../../api/client";
import { KINDS } from "../linkKinds";

export interface GraphNote {
  id: string;
  /** Empty if nothing is written. */
  name: string;
  /** Null for a note with no type. */
  type: string | null;
  /**
   * Links from the middle note: 0 is the middle note itself. A graph with no
   * middle note, such as a space's, gives every note 1.
   */
  steps: number;
  /** Set when the dot is a group of notes, not a note. */
  group?: { count: number; separate: boolean };
  /** Set when the dot is a person, place or idea AI found, with no note. */
  found?: FoundKind;
}

export interface NoteLink {
  id: string;
  from: string;
  to: string;
  kind: LinkKind;
  origin: Origin;
  /** The paragraph of the first note that held it, if it was in the text. */
  passageId: string | null;
  /** Null with a passage ID means that paragraph has been removed. */
  passageText: string | null;
}

/** The links between two dots, one of them a group, counted. */
export interface CountLink {
  id: string;
  from: string;
  to: string;
  count: number;
  /** None of the counted links is one you made. */
  aiOnly: boolean;
}

/** Joins a find to a note that mentions it. */
export interface MentionLink {
  id: string;
  /** The find. */
  from: string;
  /** The note with the sentence. */
  to: string;
  /** The name the note has it by. */
  asName: string;
  passageId: string;
  passageText: string;
}

export type GraphLink = NoteLink | CountLink | MentionLink;

export function isCount(link: GraphLink): link is CountLink {
  return "count" in link;
}

export function isMention(link: GraphLink): link is MentionLink {
  return "asName" in link;
}

export function countWords({ count }: CountLink): string {
  return count === 1 ? "1 link" : `${String(count)} links`;
}

export function isAi(link: GraphLink): boolean {
  if (isCount(link)) {
    return link.aiOnly;
  }
  return isMention(link) || link.origin === "ai";
}

/** The words on a link's line. */
export function linkWords(link: GraphLink): string {
  if (isCount(link)) {
    return countWords(link);
  }
  return isMention(link) ? "mentioned in" : KINDS[link.kind];
}

export interface Graph {
  /** Best first, the middle note first of all if there is one. */
  notes: GraphNote[];
  links: GraphLink[];
  /** The dot to move to when this graph is first drawn. */
  focus?: string;
}

/** What was chosen on the drawing or in the list. */
export interface Picked {
  kind: "note" | "link";
  id: string;
}

export type OnPick = (picked: Picked, opener: HTMLElement | null) => void;

export function noteName(note: GraphNote | undefined): string {
  // An empty name is no name.
  const name = note?.name ?? "";
  return name === "" ? "Untitled" : name;
}

/** What a dot is, under or beside its name. */
export function kindOf({ type, group, found }: GraphNote): string {
  if (found) {
    return `found ${found}`;
  }
  if (!group) {
    return type ?? "No type";
  }
  const notes = group.count === 1 ? "1 note" : `${String(group.count)} notes`;
  return group.separate ? `${notes}, separate space` : notes;
}

/** The link read the way it points, such as "Rivers causes Floods". */
export function sayLink(
  link: GraphLink,
  notes: Map<string, GraphNote>,
): string {
  const from = noteName(notes.get(link.from));
  const to = noteName(notes.get(link.to));
  return isCount(link)
    ? `${from} and ${to}`
    : `${from} ${linkWords(link)} ${to}`;
}

/** The name of a link's button. */
export function linkName(
  link: GraphLink,
  notes: Map<string, GraphNote>,
): string {
  const said = sayLink(link, notes);
  if (isCount(link)) {
    return `${said}, ${countWords(link)}`;
  }
  return `${said}, ${isAi(link) ? "AI's link" : "your link"}`;
}

export function byId(notes: GraphNote[]): Map<string, GraphNote> {
  return new Map(notes.map((note) => [note.id, note]));
}
