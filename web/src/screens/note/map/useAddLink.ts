/** What is typed, the notes that fit it and the row chosen. */
import { useState, type KeyboardEvent } from "react";

import type { LinkKind } from "../../../api/client";
import { createTarget } from "../linkApi";
import { choicesFor, type Choice } from "../linkChoices";
import { useTargets } from "../useTargets";
import { NOT_SAVED, type AddTarget } from "./useLinks";

export interface Adding {
  noteId: string;
  onAdd: (target: AddTarget, kind: LinkKind) => void;
  onFail: (words: string) => void;
}

const STEPS: Partial<Record<string, number>> = { ArrowDown: 1, ArrowUp: -1 };

export function useAddLink({ noteId, onAdd, onFail }: Adding) {
  const [words, setWords] = useState("");
  const [kind, setKind] = useState<LinkKind>("relates_to");
  const [chosen, setChosen] = useState({ words: "", index: 0 });
  const open = words.trim() !== "";
  const { targets, retry } = useTargets(open ? words : null, noteId);
  const choices = open ? choicesFor(targets, words) : [];
  const index =
    chosen.words === words ? Math.min(chosen.index, choices.length - 1) : 0;

  async function create(name: string, spaceId: string | null) {
    setWords("");
    const made = await createTarget(name, spaceId);
    if (made) {
      onAdd({ noteId: made, name }, kind);
    } else {
      onFail(NOT_SAVED);
    }
  }

  function choose(choice: Choice | undefined) {
    if (choice?.kind === "retry") {
      retry();
    } else if (choice?.kind === "create") {
      void create(choice.name, choice.spaceId);
    } else if (choice) {
      setWords("");
      onAdd(choice.target, choice.target.realLife ? "based_on" : kind);
    }
  }

  function onKeyDown(event: KeyboardEvent) {
    const step = STEPS[event.key];
    if (step && choices.length > 0) {
      event.preventDefault();
      const next = (index + step + choices.length) % choices.length;
      setChosen({ words, index: next });
    } else if (event.key === "Escape") {
      setWords("");
    }
  }

  const pick = () => {
    choose(choices[index]);
  };
  const found = { open, targets, choices, index, choose, pick };
  return { words, setWords, kind, setKind, onKeyDown, ...found };
}
