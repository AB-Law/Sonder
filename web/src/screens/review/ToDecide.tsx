/** The question in front, its four answers, and the undo of the last one. */
import { useMemo, useState } from "react";

import { BUTTON } from "../../shared/controlStyles";
import { PrimaryButton } from "../../shared/PrimaryButton";
import { NameDialog } from "./NameDialog";
import { NoteDialog } from "./NoteDialog";
import { QuestionCard } from "./QuestionCard";
import {
  approve,
  approveNewName,
  approveOtherNote,
  reject,
  takeBack,
  type Waiting,
} from "./reviewApi";
import { useKeys, type Keys } from "./useKeys";
import type { Queue, Undo } from "./useReview";

/** A yes or a no, which is undone by taking it back. */
async function sent(done: Promise<boolean>, id: string): Promise<Undo | null> {
  return (await done) ? () => takeBack(id) : null;
}

function answersTo(queue: Queue, card: Waiting | undefined) {
  const id = card?.suggestion_id;
  return {
    approve: () => {
      if (id) {
        void queue.answer("Approved.", () => sent(approve(id), id));
      }
    },
    reject: () => {
      if (id) {
        void queue.answer("Rejected. AI will not ask this again.", () =>
          sent(reject(id), id),
        );
      }
    },
    skip: () => {
      if (id) {
        queue.skip(id);
      }
    },
  };
}

interface EditProps {
  queue: Queue;
  card: Waiting;
  onClose: () => void;
}

const CHANGED = "Approved with your change.";

function EditDialog({ queue, card, onClose }: EditProps) {
  const id = card.suggestion_id;
  if (card.about === "note") {
    return (
      <NoteDialog
        card={card}
        onClose={onClose}
        onChoose={(noteId) =>
          queue.answer(CHANGED, () => approveOtherNote(id, noteId))
        }
      />
    );
  }
  return (
    <NameDialog
      card={card}
      onClose={onClose}
      onChoose={(newer) =>
        queue.answer(CHANGED, () =>
          sent(newer ? approveNewName(id) : approve(id), id),
        )
      }
    />
  );
}

interface ButtonsProps {
  onApprove: () => void;
  onReject: () => void;
  onEdit: () => void;
  onSkip: () => void;
}

function Buttons({ onApprove, onReject, onEdit, onSkip }: ButtonsProps) {
  return (
    <div className="review-answers">
      <PrimaryButton onClick={onApprove}>
        Approve <kbd aria-hidden="true">A</kbd>
      </PrimaryButton>
      <button type="button" className={BUTTON} onClick={onReject}>
        Reject <kbd aria-hidden="true">R</kbd>
      </button>
      <button type="button" className={BUTTON} onClick={onEdit}>
        Edit <kbd aria-hidden="true">E</kbd>
      </button>
      <button type="button" className={BUTTON} onClick={onSkip}>
        Skip for now
      </button>
    </div>
  );
}

/** Says what the last answer did, and offers to take it back. */
function Last({ queue }: { queue: Queue }) {
  const { last } = queue;
  return (
    <div className={last ? "review-last" : undefined}>
      <span role="status">{last?.words}</span>
      {last?.undo && (
        <button
          type="button"
          className={BUTTON}
          onClick={() => void queue.undo()}
        >
          Undo <kbd aria-hidden="true">U</kbd>
        </button>
      )}
    </div>
  );
}

function Nothing() {
  return (
    <div className="grid gap-2">
      <h2 className="font-writing text-2xl">Nothing to decide</h2>
      <p>
        New questions appear here after AI reads your notes. Links it is sure
        about are added without asking, and marked “AI”.
      </p>
    </div>
  );
}

export function ToDecide({ queue }: { queue: Queue }) {
  const card = queue.waiting[0];
  const [editing, setEditing] = useState<Waiting | null>(null);
  const { approve: yes, reject: no, skip } = answersTo(queue, card);
  const keys = useMemo<Keys>(
    () => ({
      a: yes,
      r: no,
      e: () => {
        setEditing(card ?? null);
      },
      u: () => void queue.undo(),
    }),
    [yes, no, card, queue],
  );
  useKeys(keys, editing === null);

  return (
    <div className="grid gap-4">
      {card ? (
        <>
          <QuestionCard card={card} />
          <Buttons
            onApprove={yes}
            onReject={no}
            onEdit={keys.e}
            onSkip={skip}
          />
        </>
      ) : (
        <Nothing />
      )}
      <Last queue={queue} />
      {editing && (
        <EditDialog
          key={editing.suggestion_id}
          queue={queue}
          card={editing}
          onClose={() => {
            setEditing(null);
          }}
        />
      )}
    </div>
  );
}
