/**
 * Search over whatever screen you are on: the first few results, and the way to
 * all of them with filters. Arrows move between results, and Escape closes.
 */
import { useEffect, useRef, type KeyboardEvent, type MouseEvent } from "react";

import { BUTTON } from "../../shared/controlStyles";
import { onAddressChange } from "../../shared/noteAddress";
import {
  closeSearchBox,
  openSearch,
  useSearchBoxOpen,
} from "../../shared/searchAddress";
import type { Loaded } from "../../shared/useLoad";
import { useModalDialog } from "../../shared/useModalDialog";
import { counted } from "./counted";
import { NO_FILTERS } from "./filters";
import { MeaningOff, Outcome, type Answer } from "./Outcome";
import { remember, type Asked } from "./remembered";
import { useSearch } from "./useSearch";

/** The rest are on the search screen. */
const FEW = 6;

const empty = (): Asked => ({ words: "", filters: NO_FILTERS });
const keepNothing = () => undefined;

/** The box and its results, in the order the arrows go through them. */
function stops(within: HTMLElement): HTMLElement[] {
  return [...within.querySelectorAll<HTMLElement>("input, li a")];
}

function moveWithArrows(event: KeyboardEvent<HTMLElement>): void {
  const step = { ArrowDown: 1, ArrowUp: -1 }[event.key];
  if (step === undefined) {
    return;
  }
  event.preventDefault();
  const all = stops(event.currentTarget);
  const here = all.findIndex((stop) => stop === document.activeElement);
  all[Math.min(Math.max(here + step, 0), all.length - 1)]?.focus();
}

function firstFew(state: Loaded<Answer>): Loaded<Answer> {
  if (state.kind !== "ready") {
    return state;
  }
  const notes = state.value.notes.slice(0, FEW);
  return { kind: "ready", value: { ...state.value, notes } };
}

/** A result that opens in place has done what the box was for. */
function opensInPlace(event: MouseEvent): boolean {
  const link = event.target instanceof Element && event.target.closest("li a");
  return Boolean(link) && !(event.ctrlKey || event.metaKey || event.shiftKey);
}

/** Closes the box, and shows all of the results for what was in it. */
function openAll(asked: Asked, close: () => void): void {
  close();
  openSearch();
  remember(asked);
}

interface WordsProps {
  words: string;
  onChange: (words: string) => void;
  /** Opens the first result. */
  onEnter: () => void;
  onClose: () => void;
}

function Words({ words, onChange, onEnter, onClose }: WordsProps) {
  return (
    <form
      role="search"
      className="flex items-center gap-2"
      onSubmit={(event) => {
        event.preventDefault();
        onEnter();
      }}
    >
      <input
        type="search"
        aria-label="Words to find"
        placeholder="Words, or what it was about"
        autoComplete="off"
        autoFocus
        maxLength={200}
        value={words}
        onChange={(event) => {
          onChange(event.target.value);
        }}
        className="min-w-0 flex-1 rounded-[10px] border border-control bg-panel px-4 py-3 font-writing text-xl"
      />
      <button type="button" className={BUTTON} onClick={onClose}>
        Close
      </button>
    </form>
  );
}

function Box() {
  const { close, dialogProps } = useModalDialog(closeSearchBox);
  const { asked, setAsked, state, retry, now } = useSearch(empty, keepNothing);
  const results = useRef<HTMLDivElement>(null);
  const typed = asked.words.trim() !== "";
  // Back, or anything else that changes the screen underneath, closes the box.
  useEffect(() => onAddressChange(close), [close]);

  return (
    <dialog
      {...dialogProps}
      aria-label="Search"
      className="mx-auto mt-20 mb-auto max-h-[75dvh] w-[min(46rem,calc(100%-2rem))] overflow-y-auto rounded-2xl border border-control bg-page p-0 text-ink backdrop:bg-black/60 max-sm:m-0 max-sm:h-dvh max-sm:max-h-none max-sm:w-full max-sm:max-w-none max-sm:rounded-none max-sm:border-0"
    >
      <div className="grid gap-3 p-4" onKeyDown={moveWithArrows}>
        <Words
          words={asked.words}
          onChange={(words) => {
            setAsked({ ...asked, words });
          }}
          onEnter={() => {
            now();
            results.current?.querySelector<HTMLElement>("li a")?.click();
          }}
          onClose={close}
        />
        {typed && <MeaningOff state={state} />}
        <p role="status" className="text-sm text-quiet">
          {counted(typed, state)}
        </p>
        <div
          ref={results}
          onClickCapture={(event) => {
            if (opensInPlace(event)) {
              close();
            }
          }}
        >
          {typed && <Outcome typed state={firstFew(state)} onRetry={retry} />}
        </div>
        <button
          type="button"
          className="min-h-11 cursor-pointer justify-self-end px-2 text-sm text-accent underline"
          onClick={() => {
            openAll(asked, close);
          }}
        >
          All results, with filters
        </button>
      </div>
    </dialog>
  );
}

export function SearchBox() {
  return useSearchBoxOpen() ? <Box /> : null;
}
