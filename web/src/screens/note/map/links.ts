/** A link as the map shows it: going out or coming in, and where it came from. */
import type {
  Backlink,
  Link,
  OutgoingLink,
  Paragraph,
} from "../../../api/client";
import { KINDS } from "../../../shared/linkKinds";

export type Source =
  | { kind: "sentence"; passageId: string; text: string }
  /** It was in a paragraph, which has since been removed. */
  | { kind: "gone" }
  /** It was never in the text. */
  | { kind: "none" };

export interface MapLink {
  link: Link;
  /** The note at the other end. */
  otherId: string;
  /** Null once that note is deleted. */
  otherName: string | null;
  incoming: boolean;
  source: Source;
}

function sourceOf(link: Link, text: string | null | undefined): Source {
  if (link.passage_id === null) {
    return { kind: "none" };
  }
  return text
    ? { kind: "sentence", passageId: link.passage_id, text }
    : { kind: "gone" };
}

export function goingOut(
  links: OutgoingLink[],
  paragraphs: Paragraph[],
): MapLink[] {
  const texts = new Map(paragraphs.map(({ id, text }) => [id, text]));
  return links.map(({ link, target_name }) => ({
    link,
    otherId: link.to_note_id,
    otherName: target_name,
    incoming: false,
    source: sourceOf(link, texts.get(link.passage_id ?? "")),
  }));
}

/** A note's link to itself is already among those going out. */
export function comingIn(links: Backlink[], noteId: string): MapLink[] {
  return links
    .filter(({ link }) => link.from_note_id !== noteId)
    .map(({ link, source_name, passage_text }) => ({
      link,
      otherId: link.from_note_id,
      otherName: source_name,
      incoming: true,
      source: sourceOf(link, passage_text),
    }));
}

export function otherName({ otherName }: MapLink): string {
  return otherName === null ? "Deleted note" : otherName || "Untitled";
}

/** The link read the way it points, such as "Rivers causes Floods". */
export function phrase(each: MapLink, noteName: string): string {
  const here = noteName || "Untitled";
  const [from, to] = each.incoming
    ? [otherName(each), here]
    : [here, otherName(each)];
  return `${from} ${KINDS[each.link.kind]} ${to}`;
}
