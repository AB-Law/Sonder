import { useState } from "react";

import { FormDialog } from "../../shared/FormDialog";
import {
  sortThought,
  type Choice,
  type Sorted,
  type Thought,
  type TitleIds,
} from "./inboxApi";
import { SortFields } from "./SortFields";

const PROBLEMS: Record<Sorted, string> = {
  sorted: "",
  gone: "Sonder could not move it. It may already be sorted.",
  linked:
    "It is linked to other notes, so it cannot join that space. Choose another.",
  failed: "Sonder could not move it. Try again.",
};

interface Props {
  thought: Thought;
  onSorted: () => void;
  /** It was not there to sort, so the list is out of date. */
  onGone: () => void;
  onClose: () => void;
}

/** Gives a thought a title, space, type, collection and labels, if wanted. */
export function SortDialog({ thought, onSorted, onGone, onClose }: Props) {
  const [choice, setChoice] = useState<Choice>({
    title: "",
    typeId: "",
    collectionId: "",
    spaceId: "",
    labels: "",
  });
  const [ids] = useState<TitleIds>(() => ({
    version_id: crypto.randomUUID(),
    paragraph_id: crypto.randomUUID(),
  }));
  const set = (change: Partial<Choice>) => {
    setChoice((now) => ({ ...now, ...change }));
  };

  async function save() {
    const sorted = await sortThought(thought.note_id, choice, ids);
    if (sorted === "sorted") {
      onSorted();
    } else if (sorted === "gone") {
      onGone();
    }
    return PROBLEMS[sorted];
  }

  return (
    <FormDialog
      title="Sort this thought"
      note="The words you captured stay the same, and so does their history."
      action="Move to Library"
      onSave={save}
      onClose={onClose}
    >
      <p className="line-clamp-4 border-l-2 border-accent pl-3.5 font-writing text-[19px] whitespace-pre-wrap wrap-anywhere">
        {thought.words}
      </p>
      <SortFields noteId={thought.note_id} choice={choice} onChange={set} />
    </FormDialog>
  );
}
