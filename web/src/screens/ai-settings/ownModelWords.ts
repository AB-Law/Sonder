/** What the screen says about the model you run yourself. */
import type {
  KeyCheckResult,
  LocalState,
  LocalStatus,
  RunsOn,
} from "../../api/client";

interface StateWords {
  title: string;
  told: string;
  trouble: boolean;
}

const STATES: Record<
  LocalState,
  { title: string; told: (model: string) => string }
> = {
  running: {
    title: "Running",
    told: (model) => `${model} answers at this address.`,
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
    title: "Online address, not used",
    told: () =>
      "Choose “In the cloud”, then “Your own online server”, to use it.",
  },
};

/** For an online server, being outside is what is wanted. */
function onlineWords(state: LocalState): StateWords {
  if (state === "outside") {
    return {
      title: "Counts as cloud AI",
      told: "Sonder cannot count what it costs, so your monthly limit does not cover it.",
      trouble: false,
    };
  }
  return {
    title: "Not used",
    told: "This is not an online address. Type your server’s https address.",
    trouble: true,
  };
}

export function stateWords(local: LocalStatus, runsOn: RunsOn): StateWords {
  if (runsOn === "own_server") {
    return onlineWords(local.state);
  }
  const { title, told } = STATES[local.state];
  return { title, told: told(local.model), trouble: local.state !== "running" };
}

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
