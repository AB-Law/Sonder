/** The box to ask in, with who will answer said before anything is sent. */
import type { KeyboardEvent, RefObject, SyntheticEvent } from "react";

import type { AnsweringPlace } from "../../api/client";
import type { Choice } from "./answerers";
import { ask, stop } from "./asking";
import { change } from "./conversation";

const MAX_ASKED = 1_000;

interface Props {
  boxId: string;
  box: RefObject<HTMLTextAreaElement | null>;
  choices: readonly Choice[];
  choice: Choice | null;
  draft: string;
  working: boolean;
}

function send(draft: string, choice: Choice | null): void {
  const question = draft.trim();
  if (question && choice) {
    change({ draft: "" });
    void ask({ question, place: choice.place, who: choice.who });
  }
}

/** Enter asks, and Shift with Enter starts a new line. */
function isSend(event: KeyboardEvent): boolean {
  return (
    event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing
  );
}

function toPlace(value: string): AnsweringPlace {
  return value === "cloud" ? "cloud" : "local";
}

function Who({ choices, choice }: Pick<Props, "choices" | "choice">) {
  if (!choice) {
    return <p className="assistant-goes">Nothing can be sent yet.</p>;
  }
  return (
    <>
      <label className="assistant-pick">
        Answer with
        <select
          value={choice.place}
          onChange={(event) => {
            change({ place: toPlace(event.target.value) });
          }}
        >
          {choices.map((one) => (
            <option key={one.place} value={one.place} disabled={one.paused}>
              {one.label}
            </option>
          ))}
        </select>
      </label>
      <p className="assistant-goes">{choice.goes}</p>
    </>
  );
}

export function AskForm({ boxId, box, ...props }: Props) {
  const { choices, choice, draft, working } = props;

  function submit(event: SyntheticEvent) {
    event.preventDefault();
    if (working) {
      stop();
    } else {
      send(draft, choice);
    }
  }

  return (
    <form className="assistant-ask" onSubmit={submit}>
      <label className="sr-only" htmlFor={boxId}>
        Your question
      </label>
      <textarea
        id={boxId}
        ref={box}
        rows={2}
        maxLength={MAX_ASKED}
        autoFocus
        placeholder="Ask about what you wrote"
        value={draft}
        onChange={(event) => {
          change({ draft: event.target.value });
        }}
        onKeyDown={(event) => {
          if (isSend(event)) {
            event.preventDefault();
            if (!working) {
              send(draft, choice);
            }
          }
        }}
      />
      <div className="assistant-send">
        <Who choices={choices} choice={choice} />
        {/* Kept focusable with no model, so the keyboard does not lose it. */}
        <button
          type="submit"
          className="assistant-go"
          aria-disabled={!working && !choice}
        >
          {working ? "Stop" : "Ask"}
        </button>
      </div>
    </form>
  );
}
