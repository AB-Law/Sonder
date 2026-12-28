import type { KeyboardEvent } from "react";

import type { Status } from "./useCapture";

const PROBLEMS: Partial<Record<Status, string>> = {
  empty: "Write something first.",
  failed: "Not saved: Sonder did not answer. Your words are still here.",
  "signed-out":
    "Not saved: your sign-in ran out. Copy your words, then sign in again.",
};

interface Props {
  words: string;
  status: Status;
  onWrite: (words: string) => void;
  onSave: () => void;
}

/** Where the thought is written, and what went wrong with saving it. */
export function ThoughtBox({ words, status, onWrite, onSave }: Props) {
  const problem = PROBLEMS[status];

  function pressed(event: KeyboardEvent) {
    if (event.key === "Enter" && (event.ctrlKey || event.metaKey)) {
      event.preventDefault();
      onSave();
    }
  }

  return (
    <>
      <textarea
        aria-label="Your thought"
        placeholder="No title, no type. Just write it down."
        rows={5}
        readOnly={status === "saving"}
        value={words}
        onChange={(event) => {
          onWrite(event.target.value);
        }}
        onKeyDown={pressed}
        className="w-full rounded-[10px] border border-control bg-panel p-3 font-writing text-lg"
      />
      {problem && (
        <p role="alert" className="text-sm font-medium text-danger">
          {problem}
        </p>
      )}
    </>
  );
}
