/** What every graph screen reads besides its own notes. */
import type { NearLink } from "../../api/client";
import { allGroups } from "../groupApi";
import { allTypes } from "../typeApi";
import { typeChoices, type Choices } from "./filters";
import type { GraphLink } from "./model";

export interface Marking {
  /** Every type a dot can have, in the order their marks are given. */
  typeNames: string[];
  /** What the filters offer. */
  choices: Choices;
}

export async function readMarking(): Promise<Marking | null> {
  const [types, tags] = await Promise.all([allTypes(), allGroups("tags")]);
  if (!types || !tags) {
    return null;
  }
  return {
    typeNames: [...types.map((type) => type.name), "Journal", "Inbox"],
    choices: {
      types: typeChoices(types),
      tags: tags.map(({ id, name }) => ({ value: id, label: name })),
    },
  };
}

export function linkOf(link: NearLink): GraphLink {
  return {
    id: link.id,
    from: link.from_note_id,
    to: link.to_note_id,
    kind: link.kind,
    origin: link.origin,
    passageId: link.passage_id,
    passageText: link.passage_text,
  };
}
