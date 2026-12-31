/** The server would not answer. It says why, and what can be done about it. */
import type { Reason } from "../../api/client";
import { AI_SETTINGS_ADDRESS } from "../../shared/aiSettingsAddress";
import type { Choice } from "./answerers";

interface Props {
  reason: Reason;
  detail: string;
  last: boolean;
  /** The model on this computer, if it can answer. */
  local: Choice | null;
  onAgain: () => void;
  onLocal: (local: Choice) => void;
  onAfresh: () => void;
}

const HEADINGS: Record<Reason, string> = {
  new_conversation: "This conversation can’t be continued",
  private_earlier: "The cloud can’t continue this",
  no_model: "That model can’t be used",
  cap_reached: "Cloud limit reached",
  failed: "No answer this time",
};

type Offer = "local" | "afresh" | "again" | "settings";

const OFFERS: Record<Reason, readonly Offer[]> = {
  new_conversation: ["afresh"],
  private_earlier: ["local", "afresh"],
  no_model: ["again", "settings"],
  cap_reached: ["local"],
  failed: ["again"],
};

function Offers({ reason, local, onAgain, onLocal, onAfresh }: Props) {
  const offers = OFFERS[reason];

  return (
    <p className="assistant-offers">
      {offers.includes("local") && local && (
        <button
          type="button"
          className="assistant-action"
          onClick={() => {
            onLocal(local);
          }}
        >
          Ask on this computer
        </button>
      )}
      {offers.includes("afresh") && (
        <button type="button" className="assistant-action" onClick={onAfresh}>
          Ask in a new conversation
        </button>
      )}
      {offers.includes("again") && (
        <button type="button" className="assistant-action" onClick={onAgain}>
          Try again
        </button>
      )}
      {offers.includes("settings") && (
        <a href={`/${AI_SETTINGS_ADDRESS}`}>AI settings</a>
      )}
    </p>
  );
}

export function Refused(props: Props) {
  return (
    <div role="alert">
      <h3>{HEADINGS[props.reason]}</h3>
      <p>{props.detail}</p>
      {props.last && <Offers {...props} />}
    </div>
  );
}
