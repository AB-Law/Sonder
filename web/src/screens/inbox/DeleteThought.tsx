/** The question before a thought is deleted from the Inbox. */
import { FormDialog } from "../../shared/FormDialog";
import { deleteThought, type Thought } from "./inboxApi";

interface Props {
  thought: Thought;
  onDeleted: () => void;
  onClose: () => void;
}

export function DeleteThought({ thought, onDeleted, onClose }: Props) {
  return (
    <FormDialog
      title="Delete this thought?"
      note="You can restore it from the bin, in the Library, for 30 days."
      action="Move to bin"
      onSave={async () => {
        const problem = await deleteThought(thought.note_id);
        if (!problem) {
          onDeleted();
        }
        return problem;
      }}
      onClose={onClose}
      warning
    >
      <p className="font-writing whitespace-pre-wrap wrap-anywhere">
        {thought.words}
      </p>
    </FormDialog>
  );
}
