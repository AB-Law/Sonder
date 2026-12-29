/** What the screen says about the model you run yourself. */
import type { KeyCheckResult, LocalState, LocalStatus } from "../../api/client";

export const STATES: Record<
  LocalState,
  { title: string; told: (model: string) => string }
> = {
  running: {
    title: "Running",
    told: () => "Reads every note you have not marked “No AI”.",
  },
  off: {
    title: "Not running",
    told: () => "Open the program that runs your model, such as LM Studio.",
  },
  no_model: {
    title: "Model not found",
    told: (model) => `The server does not have ${model}. Download it there.`,
  },
  not_local: {
    title: "Not used",
    told: () =>
      "This model or address is not on your computer, so Sonder sends it nothing.",
  },
  not_confirmed: {
    title: "Not used yet",
    told: () => "Tick that the model runs on your computer, then save.",
  },
  outside: {
    title: "Not on this computer",
    told: () =>
      "This address is outside your computer and network, so it counts as cloud AI and is used instead of a company below. Journal and Inbox text is not sent to it unless you allow a page. Sonder cannot count what it costs, so your monthly limit does not cover it.",
  },
};

export function searchWords(local: LocalStatus): string {
  if (local.state === "outside") {
    return "Search by meaning needs a model on your computer. It never uses an outside address.";
  }
  return local.search_model
    ? `Search by meaning uses ${local.search_model}, found at this address.`
    : "Search by meaning needs bge-m3, which this address does not offer.";
}

export function testedWords(result: KeyCheckResult | null): string {
  switch (result) {
    case "works":
      return "The model answered.";
    case "rejected":
      return "The server refused the key.";
    case "unreachable":
      return "No answer. Check the address, the model name and that the server is running.";
    case "no_such_model":
    case "failed":
      return "The model did not answer as expected. Try another message type or thinking setting.";
    case null:
      return "The test did not run. Check the address.";
  }
}
