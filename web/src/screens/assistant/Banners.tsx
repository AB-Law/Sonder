/** What stops a model answering, said before anything is asked. */
import type { AnsweringModels } from "../../api/client";
import { AI_SETTINGS_ADDRESS } from "../../shared/aiSettingsAddress";
import type { Loaded } from "../../shared/useLoad";
import type { Choice } from "./answerers";

function limitWords(choices: readonly Choice[]): string | null {
  if (!choices.some((choice) => choice.paused)) {
    return null;
  }
  return choices.some((choice) => !choice.paused)
    ? "This month’s cloud limit is reached, so answers come from this computer."
    : "This month’s cloud limit is reached. Start AI on this computer to keep asking.";
}

interface Props {
  models: Loaded<AnsweringModels>;
  choices: readonly Choice[];
  onRetry: () => void;
}

export function Banners({ models, choices, onRetry }: Props) {
  if (models.kind === "failed") {
    return (
      <p className="assistant-banner" role="alert">
        Couldn’t check which model can answer.{" "}
        <button type="button" onClick={onRetry}>
          Try again
        </button>
      </p>
    );
  }
  if (models.kind === "ready" && choices.length === 0) {
    return (
      <p className="assistant-banner" role="status">
        No model is available. Start AI on this computer, or add a key in{" "}
        <a href={`/${AI_SETTINGS_ADDRESS}`}>AI settings</a>.
      </p>
    );
  }
  const limit = limitWords(choices);
  return (
    limit && (
      <p className="assistant-banner" role="status">
        {limit}
      </p>
    )
  );
}
