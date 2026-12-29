/** How companies, models, money and failures are written. */
import type { Company, KeyCheckResult, Spending } from "../../api/client";

export const COMPANIES: Company[] = ["anthropic", "openai"];

export const COMPANY_NAMES: Record<Company, string> = {
  anthropic: "Anthropic",
  openai: "OpenAI",
};

export const COMPANY_TITLES: Record<Company, string> = {
  anthropic: "Anthropic (Claude)",
  openai: "OpenAI",
};

const CHEAP_MODELS = new Set(["claude-haiku-5-5", "gpt-6-luna"]);

/** "claude-haiku-4-5" as "Claude Haiku 4.5". */
export function cloudModelName(model: string): string {
  const name = model
    .replace(/(\d)-(\d)/g, "$1.$2")
    .replace(/^gpt-/, "GPT-")
    .split("-")
    .map((word) => word.charAt(0).toUpperCase() + word.slice(1))
    .join(model.startsWith("gpt-") ? "-" : " ")
    .replace(/^(GPT-[^-]+)-/, "$1 ");
  return CHEAP_MODELS.has(model) ? `${name} (low cost)` : name;
}

const LOCAL_MODEL_NAMES: Record<string, string> = {
  "gemma4:12b": "Recommended (medium size)",
  "gpt-oss:20b": "Larger (gpt-oss, about 14 GB)",
};

export function localModelName(model: string): string {
  return LOCAL_MODEL_NAMES[model] ?? model;
}

const MILLION = 1_000_000;

export function asDollars(microdollars: number): string {
  return (microdollars / MILLION).toFixed(2);
}

export function fromDollars(dollars: number): number {
  return Math.round(dollars * MILLION);
}

function inUtc(day: Date, options: Intl.DateTimeFormatOptions): string {
  return new Intl.DateTimeFormat("en-GB", {
    ...options,
    timeZone: "UTC",
  }).format(day);
}

/** The month being counted, and the day the count starts again. */
export function monthWords({ resets_on }: Spending) {
  const next = new Date(`${resets_on}T00:00:00Z`);
  const current = new Date(next.getTime() - 1);
  return {
    month: inUtc(current, { month: "long" }),
    resets: inUtc(next, { day: "numeric", month: "long" }),
  };
}

export function testWords(
  result: KeyCheckResult | "unreadable",
  company: Company,
  lastFour: string,
): string {
  const name = COMPANY_NAMES[company];
  switch (result) {
    case "works":
      return "The key works.";
    case "rejected":
      return `${name} refused the key that ends in ${lastFour}. Replace it with a working one.`;
    case "no_such_model":
      return `${name} accepted the key, but does not have the chosen model.`;
    case "unreachable":
      return `${name} did not answer. Check your connection and test again.`;
    case "unreadable":
      return "The saved key cannot be read. Enter it again.";
    case "failed":
      return "The test did not finish. Try again.";
  }
}

const FAILURES: Record<string, string> = {
  ModelFailedError: "the AI could not answer",
  InvalidAnswerError: "the AI's answer made no sense",
  KeyRejectedError: "the company did not accept the key",
  UnreadablePassageError: "a paragraph could not be read",
};

export function failureWords(attempts: number, failure: string): string {
  const why = FAILURES[failure] ?? "something went wrong";
  return `Failed after ${String(attempts)} tries: ${why}.`;
}
