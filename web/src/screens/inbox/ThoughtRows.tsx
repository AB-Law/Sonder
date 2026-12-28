import { useRef, type KeyboardEvent } from "react";

import { BUTTON } from "../../shared/controlStyles";
import { capturedWhen } from "./capturedWhen";
import type { Thought } from "./inboxApi";

const STEPS: Record<string, number> = {
  j: 1,
  ArrowDown: 1,
  k: -1,
  ArrowUp: -1,
};

/** A key held with these belongs to the browser. */
function isCommand({ ctrlKey, metaKey, altKey }: KeyboardEvent): boolean {
  return ctrlKey || metaKey || altKey;
}

interface Props {
  thoughts: Thought[];
  onSort: (thought: Thought) => void;
}

/**
 * The thoughts waiting. While one has the keyboard, J, K and the arrows move
 * between them and E sorts it.
 */
export function ThoughtRows({ thoughts, onSort }: Props) {
  const list = useRef<HTMLUListElement>(null);

  function pressed(event: KeyboardEvent) {
    const buttons = [...(list.current?.querySelectorAll("button") ?? [])];
    const here = buttons.findIndex((button) => button === event.target);
    const thought = thoughts[here];
    if (!thought || isCommand(event)) {
      return;
    }
    const step = STEPS[event.key];
    if (step) {
      event.preventDefault();
      buttons[here + step]?.focus();
    } else if (event.key === "e") {
      event.preventDefault();
      onSort(thought);
    }
  }

  return (
    <ul
      ref={list}
      aria-label="Thoughts waiting"
      className="border-t border-line"
      onKeyDown={pressed}
    >
      {thoughts.map((thought) => (
        <li
          key={thought.note_id}
          className="flex items-start justify-between gap-4 border-b border-line py-3"
        >
          <div className="min-w-0 wrap-anywhere">
            <p className="font-writing text-[19px] leading-relaxed whitespace-pre-wrap">
              {thought.words}
            </p>
            <p className="text-sm text-quiet">
              {capturedWhen(thought.captured_at)}
            </p>
          </div>
          <button
            type="button"
            className={BUTTON}
            aria-keyshortcuts="E"
            onClick={() => {
              onSort(thought);
            }}
          >
            Sort
          </button>
        </li>
      ))}
    </ul>
  );
}
