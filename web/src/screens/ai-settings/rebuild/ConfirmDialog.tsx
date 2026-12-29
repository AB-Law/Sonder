/** The question before anything is thrown away or replaced. */
import { FormDialog } from "../../../shared/FormDialog";
import { NOT_DONE } from "./useRebuild";

const QUESTIONS = {
  cancel: {
    title: "Stop reading?",
    words: "What was read so far is thrown away. Today's results stay.",
    action: "Stop reading",
  },
  accept: {
    title: "Use the new results?",
    words:
      "They replace today's results. This cannot be undone, but you can read everything again. Your notes and your answers stay.",
    action: "Use the new results",
  },
  discard: {
    title: "Keep today's results?",
    words:
      "The new results are thrown away. Reading again takes time, and money if you use a cloud AI.",
    action: "Throw away the new ones",
  },
};

interface Props {
  about: keyof typeof QUESTIONS;
  onYes: () => Promise<boolean>;
  onClose: () => void;
}

export function ConfirmDialog({ about, onYes, onClose }: Props) {
  const { title, words, action } = QUESTIONS[about];
  return (
    <FormDialog
      title={title}
      note={words}
      action={action}
      cancel="Go back"
      warning
      onSave={async () => ((await onYes()) ? "" : NOT_DONE)}
      onClose={onClose}
    >
      {null}
    </FormDialog>
  );
}
