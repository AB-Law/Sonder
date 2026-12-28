/** Choosing who may read a note, and the warning before the cloud may. */
import { useRef, useState } from "react";

import type { PrivacyDetail, PrivacyLevel } from "../../api/client";
import { FormDialog } from "../../shared/FormDialog";
import { CALLED, CHOICES } from "./privacyWords";

interface Props {
  current: PrivacyDetail;
  /** Answers what went wrong, or "" once the level is stored. */
  onSave: (level: PrivacyLevel) => Promise<string>;
  onClose: () => void;
}

function Choices({
  chosen,
  onChoose,
}: {
  chosen: PrivacyLevel;
  onChoose: (level: PrivacyLevel) => void;
}) {
  return (
    <fieldset className="reader-choices">
      <legend className="sr-only">Who may read it</legend>
      {CHOICES.map(({ level, name, meaning }) => (
        <label key={level}>
          <input
            type="radio"
            name="level"
            checked={level === chosen}
            // The dialog opens on the level the note has now.
            ref={(input) => {
              if (input?.checked) {
                input.setAttribute("autofocus", "");
              }
            }}
            onChange={() => {
              onChoose(level);
            }}
          />
          <span>
            <strong>{name}</strong>
            <small>{meaning}</small>
          </span>
        </label>
      ))}
    </fieldset>
  );
}

function Warning({ current, onSave, onClose }: Props) {
  return (
    <FormDialog
      warning
      title="Let a cloud AI read this?"
      note="This is for this one only. You can change it back, but what was already sent cannot be taken back."
      cancel="Keep it private"
      action="Allow cloud AI"
      onSave={() => onSave("cloud_allowed")}
      onClose={onClose}
    >
      <p>
        The words of <strong>{CALLED[current.place]}</strong> may be sent over
        the internet to a cloud AI company, such as Anthropic or OpenAI.
      </p>
    </FormDialog>
  );
}

export function PrivacyDialogs({ current, onSave, onClose }: Props) {
  const [chosen, setChosen] = useState(current.level);
  const [warning, setWarning] = useState(false);
  const turning = useRef(false);

  async function choose() {
    if (chosen === current.level) {
      return "";
    }
    if (chosen === "cloud_allowed") {
      turning.current = true;
      setWarning(true);
      return "";
    }
    return onSave(chosen);
  }

  if (warning) {
    return (
      <Warning
        key="warning"
        current={current}
        onSave={onSave}
        onClose={onClose}
      />
    );
  }
  return (
    <FormDialog
      key="choose"
      title="Who may read it"
      note="It can be changed again at any time."
      action="Save"
      onSave={choose}
      // Closing to make way for the warning is not closing.
      onClose={() => {
        if (!turning.current) {
          onClose();
        }
      }}
    >
      <Choices chosen={chosen} onChoose={setChosen} />
    </FormDialog>
  );
}
