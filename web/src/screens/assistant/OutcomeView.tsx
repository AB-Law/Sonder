/** One question's state: working, stopped, refused, failed or answered. */
import type { AnsweringPlace } from "../../api/client";
import type { Choice } from "./answerers";
import { Answer } from "./Answer";
import { askAfresh, askAgain } from "./asking";
import { change, type Turn } from "./conversation";
import { Refused } from "./Refused";

interface Props {
  turn: Turn;
  /** Only the last question can be asked again. */
  last: boolean;
  choices: readonly Choice[];
}

function Working({ place }: { place: AnsweringPlace }) {
  return (
    <div role="status">
      <p>
        Reading your notes.
        {place === "local" && " On this computer this can take a minute."}
      </p>
      <div className="assistant-outline" aria-hidden="true">
        <span />
        <span />
        <span />
      </div>
    </div>
  );
}

function Stopped({ onAgain }: { onAgain: (() => void) | null }) {
  return (
    <p role="status">
      You stopped this answer.{" "}
      {onAgain && (
        <button type="button" className="assistant-action" onClick={onAgain}>
          Ask again
        </button>
      )}
    </p>
  );
}

function Failed({ onAgain }: { onAgain: (() => void) | null }) {
  return (
    <div role="alert">
      <h3>No answer this time</h3>
      <p>
        The model did not answer. Your notes are untouched.{" "}
        {onAgain && (
          <button type="button" className="assistant-action" onClick={onAgain}>
            Try again
          </button>
        )}
      </p>
    </div>
  );
}

function RefusedTurn({ turn, last, choices }: Props) {
  const { outcome, question, place, who } = turn;
  const wanted = { question, place, who };
  if (outcome.kind !== "refused") {
    return null;
  }
  return (
    <Refused
      reason={outcome.reason}
      detail={outcome.detail}
      last={last}
      local={choices.find((choice) => choice.place === "local") ?? null}
      onAgain={() => {
        askAgain(wanted);
      }}
      onLocal={(local) => {
        change({ place: "local" });
        askAgain({ question, place: "local", who: local.who });
      }}
      onAfresh={() => {
        askAfresh(wanted);
      }}
    />
  );
}

export function OutcomeView({ turn, last, choices }: Props) {
  const { outcome, question, place, who } = turn;
  const again = () => {
    askAgain({ question, place, who });
  };

  switch (outcome.kind) {
    case "working":
      return <Working place={place} />;
    case "stopped":
      return <Stopped onAgain={last ? again : null} />;
    case "failed":
      return <Failed onAgain={last ? again : null} />;
    case "refused":
      return <RefusedTurn turn={turn} last={last} choices={choices} />;
    case "answered":
      return <Answer turnId={turn.id} reply={outcome.reply} />;
  }
}
