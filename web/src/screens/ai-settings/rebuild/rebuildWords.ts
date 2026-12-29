/** How costs, times and changes are written. */
import { asDollars, cloudModelName, COMPANY_NAMES } from "../aiWords";
import type { Change, RebuildOptions } from "./rebuildApi";

type Cloud = NonNullable<RebuildOptions["cloud"]>;

export function counted(count: number, one: string): string {
  return `${String(count)} ${one}${count === 1 ? "" : "s"}`;
}

/** "about 2 hours". The server's figure is rough, so this is rounder. */
export function duration(minutes: number): string {
  if (minutes < 90) {
    return `about ${counted(Math.max(1, minutes), "minute")}`;
  }
  return `about ${counted(Math.round(minutes / 60), "hour")}`;
}

export function cloudChoiceName({ model }: Cloud): string {
  return `${cloudModelName(model)}, private notes on this computer`;
}

export function cloudCost(cloud: Cloud): string {
  const { cost_microdollars: cost } = cloud;
  return cost > 0 && cost < 10_000
    ? "Less than $0.01."
    : `About $${asDollars(cost)}.`;
}

export function cloudDetails(cloud: Cloud): string {
  const { left_microdollars: left, cap_microdollars: cap } = cloud;
  const stays = cloud.private_notes
    ? `; ${counted(cloud.private_notes, "private note")} ${cloud.private_notes === 1 ? "stays" : "stay"} on this computer`
    : "";
  const short =
    cloud.cost_microdollars > left
      ? " That is more than is left, so reading will pause at the limit."
      : "";
  const goes = cloud.cloud_notes === 1 ? "goes" : "go";
  return `$${asDollars(left)} is left of this month's $${asDollars(cap)}. ${counted(cloud.cloud_notes, "note")} ${goes} to ${COMPANY_NAMES[cloud.company]}${stays}.${short}`;
}

const KINDS: Record<Change["kind"], string> = {
  person: "Person",
  place: "Place",
  idea: "Idea",
  link: "Link",
};

function titled(name: string | undefined): string {
  return name === undefined || name === "" ? "Untitled note" : name;
}

export function changeTitle({ kind, name, to_name }: Change): string {
  const title = titled(name);
  return kind === "link"
    ? `${KINDS[kind]}: ${title} to ${titled(to_name)}`
    : `${KINDS[kind]}: ${title}`;
}

export function changeSource({ quote, note_name }: Change): string {
  const from = titled(note_name);
  return quote ? `“${quote}” · ${from}` : from;
}

export function keptWords(answers: number): string {
  if (answers === 0) {
    return "You have no answers to carry over.";
  }
  return answers === 1
    ? "Your 1 answer is kept."
    : `All ${String(answers)} of your answers are kept.`;
}
