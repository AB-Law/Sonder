import { useCallback, useEffect, useState, type ReactNode } from "react";

import type { CaptureControl } from "../../menu/captureControl";
import { announceCaptured } from "../../shared/inboxAddress";
import { CaptureDialog } from "./CaptureDialog";
import { CaptureNotice } from "./CaptureNotice";
import { useCaptureShortcuts } from "./shortcuts";
import { useCapture, type Status } from "./useCapture";
import { useKeptThoughts } from "./useKeptThoughts";

const NOTICE_MS = 4000;

const STORED = {
  saved: "Saved to the Inbox",
  kept: "Kept on this device. It goes to the Inbox when Sonder answers.",
};

type Stored = keyof typeof STORED | null;

/** What to say on the screen itself. A closed box cannot show its own error. */
function notice(stored: Stored, open: boolean, status: Status): string | null {
  if (stored) {
    return STORED[stored];
  }
  const lost = status === "failed" || status === "signed-out";
  return lost && !open ? "Not saved. Your words are still in Capture." : null;
}

interface Props {
  /** The screens, with whatever opens the box. */
  children: (control: CaptureControl) => ReactNode;
}

/** Quick capture, on every screen of someone signed in. */
export function Capture({ children }: Props) {
  const [open, setOpen] = useState(false);
  const [stored, setStored] = useState<Stored>(null);
  const show = useCallback(() => {
    setStored(null);
    setOpen(true);
  }, []);
  const { letter, chooseLetter } = useCaptureShortcuts(show);
  const thought = useCapture((where) => {
    setStored(where);
    announceCaptured();
  });
  useKeptThoughts();

  useEffect(() => {
    if (!stored) {
      return;
    }
    const timer = window.setTimeout(() => {
      setStored(null);
    }, NOTICE_MS);
    return () => {
      window.clearTimeout(timer);
    };
  }, [stored]);

  return (
    <>
      {children({ open: show, letter })}
      <CaptureNotice words={notice(stored, open, thought.status)} />
      {open && (
        <CaptureDialog
          words={thought.words}
          status={thought.status}
          letter={letter}
          done={stored !== null}
          onWrite={thought.write}
          onSave={thought.save}
          onLetter={chooseLetter}
          onClose={() => {
            setOpen(false);
          }}
        />
      )}
    </>
  );
}
