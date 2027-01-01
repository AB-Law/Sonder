/** Who can answer now, and the words that say it before anything is sent. */
import {
  assistantWhoAnswers,
  type Answerer,
  type AnsweringModels,
  type AnsweringPlace,
} from "../../api/client";

export async function whoAnswers(): Promise<AnsweringModels | null> {
  return (await assistantWhoAnswers()).data ?? null;
}

const COMPANIES = new Map([
  ["anthropic", "Anthropic"],
  ["openai", "OpenAI"],
]);

/** A company's name, or the address of a server outside your network. */
function company(cloud: Answerer): string {
  const sent = cloud.company ?? "";
  return COMPANIES.get(sent) ?? sent;
}

export interface Choice {
  place: AnsweringPlace;
  label: string;
  /** What leaves this computer, shown beside the box. */
  goes: string;
  /** Said above the answer. */
  who: string;
  paused: boolean;
}

function local({ model }: Answerer): Choice {
  return {
    place: "local",
    label: "This computer",
    goes: `▣ Stays on this computer (${model}). Private notes are included.`,
    who: "This computer",
    paused: false,
  };
}

/** A second company is sent the question if it does the search. */
function searched({ company, searched_by: by }: Answerer): string {
  const other = by && by !== company ? COMPANIES.get(by) : undefined;
  return other ? `, and to ${other} to find the notes` : "";
}

function cloud(answerer: Answerer): Choice {
  const name = company(answerer);
  const label = name === "Anthropic" ? "Claude" : name;
  return {
    place: "cloud",
    label: `${label}, in the cloud`,
    goes: `☁ Your question goes to ${name} (${answerer.model})${searched(answerer)}. Private notes are left out.`,
    who: `Cloud: ${name}`,
    paused: answerer.paused ?? false,
  };
}

export function choices(models: AnsweringModels): Choice[] {
  return [
    ...(models.local ? [local(models.local)] : []),
    ...(models.cloud ? [cloud(models.cloud)] : []),
  ];
}

/** The one the box shows: yours if it can still answer, else the first that can. */
export function chosen(
  all: readonly Choice[],
  wanted: AnsweringPlace | null,
): Choice | null {
  const usable = all.filter((choice) => !choice.paused);
  return usable.find((choice) => choice.place === wanted) ?? usable[0] ?? null;
}
