/** How the review screen puts questions and past answers into words. */
import type { Decided, Waiting } from "./reviewApi";

const KINDS: Record<Waiting["kind"], string> = {
  person: "Person",
  place: "Place",
  idea: "Idea",
};

export function worldName(world: string): string {
  return world || "Real life";
}

/** Such as "Person · Real life". */
export function aboutLine(card: Waiting): string {
  const what = card.about === "items" ? KINDS[card.kind] : "Unsure match";
  const where = card.world_name ? `${card.world_name} only` : "Real life";
  const parts = [what, where];
  if (card.private) {
    parts.push("No cloud AI reads these words");
  }
  return parts.join(" · ");
}

function mentions(count: number): string {
  return count === 2 ? "both mentions" : `all ${String(count)} mentions`;
}

/** What pressing Approve does, said before it is pressed. */
export function effectLine(card: Waiting): string {
  if (card.about === "note") {
    return "Approve: the sentence is linked to your note. You can remove the link later.";
  }
  return (
    `Approve: one ${card.kind}, “${card.first.name}”, with ` +
    `${mentions(card.mentions ?? 2)}. Your words are not changed, ` +
    "and you can split them again."
  );
}

export function decidedTitle({ outcome, name, other_name }: Decided): string {
  switch (outcome) {
    case "merged":
    case "merged_by_hand":
      return `“${name}” and “${other_name}” are one`;
    case "not_same":
      return name.toLowerCase() === other_name.toLowerCase()
        ? `Two called “${name}” are not the same`
        : `“${name}” is not “${other_name}”`;
    case "linked":
      return `“${name}” is your note “${other_name}”`;
    case "not_note":
      return `“${name}” is not your note “${other_name}”`;
  }
}

function day(at: string): string {
  return new Date(at).toLocaleDateString("en-GB", {
    day: "numeric",
    month: "long",
  });
}

export function decidedLine({ outcome, decided_at }: Decided): string {
  const on = day(decided_at);
  switch (outcome) {
    case "merged":
    case "linked":
      return `You approved this on ${on}`;
    case "merged_by_hand":
      return `You merged these on ${on}`;
    case "not_same":
    case "not_note":
      return `You rejected this on ${on}. AI will not ask again.`;
  }
}
