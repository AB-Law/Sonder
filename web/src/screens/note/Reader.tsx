/** The "Who may read it" part of the Details panel. */
import { useRef, useState } from "react";

import type { PrivacyDetail, PrivacyLevel } from "../../api/client";
import { PrivacyDialogs } from "./PrivacyDialogs";
import { heldBack, LEVEL_NAMES, why } from "./privacyWords";
import { showParagraph } from "./showParagraph";
import { usePrivacy } from "./usePrivacy";

function HeldBack({ paragraphs }: { paragraphs: string[] }) {
  const [first] = paragraphs;
  if (first === undefined) {
    return null;
  }
  return (
    <p className="reader-notice">
      {heldBack(paragraphs.length)}{" "}
      <button
        type="button"
        className="reader-show"
        onClick={() => {
          showParagraph(first);
        }}
      >
        Show it
      </button>
    </p>
  );
}

function Level({
  current,
  onChoose,
}: {
  current: PrivacyDetail;
  onChoose: (level: PrivacyLevel) => Promise<string>;
}) {
  // Which press of Change opened the dialog, or 0 when it is shut. A dialog says
  // it has closed a moment after it does: a new one for each press means that
  // late word cannot shut a dialog opened in between.
  const [opening, setOpening] = useState(0);
  const presses = useRef(0);
  const change = useRef<HTMLButtonElement>(null);
  return (
    <>
      <strong>{LEVEL_NAMES[current.level]}</strong>
      <p>{why(current)}</p>
      <HeldBack paragraphs={current.held_back} />
      <button
        ref={change}
        type="button"
        className="note-tool"
        onClick={() => {
          presses.current += 1;
          setOpening(presses.current);
        }}
      >
        Change
      </button>
      {opening > 0 && (
        <PrivacyDialogs
          key={opening}
          current={current}
          onSave={onChoose}
          onClose={() => {
            setOpening(0);
            change.current?.focus();
          }}
        />
      )}
    </>
  );
}

export function Reader({ noteId }: { noteId: string }) {
  const { state, retry, saved, choose } = usePrivacy(noteId);
  return (
    <section className="reader" aria-labelledby="reader-name">
      <h3 id="reader-name">Who may read it</h3>
      {state.kind === "loading" && <p aria-live="polite">Loading…</p>}
      {state.kind === "failed" && (
        <div role="alert">
          <p>Who may read it did not load.</p>
          <button type="button" className="note-tool" onClick={retry}>
            Try again
          </button>
        </div>
      )}
      {state.kind === "ready" && (
        <Level
          current={state.value}
          onChoose={(level) => choose(state.value, level)}
        />
      )}
      <p aria-live="polite">{saved}</p>
    </section>
  );
}
