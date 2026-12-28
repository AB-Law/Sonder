import { useCallback, useEffect, useState, type ReactNode } from "react";

import type { CaptureControl } from "../../menu/captureControl";
import { announceCaptured } from "../../shared/inboxAddress";
import { CaptureDialog } from "./CaptureDialog";
import { CaptureNotice } from "./CaptureNotice";
import { useCaptureShortcuts } from "./shortcuts";
import { useCapture, type Status } from "./useCapture";

const NOTICE_MS = 4000;

/** What to say on the screen itself. A closed box cannot show its own error. */
function notice(saved: boolean, open: boolean, status: Status): string | null {
  if (saved) {
    return "Saved to the Inbox";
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
  const [saved, setSaved] = useState(false);
  const show = useCallback(() => {
    setSaved(false);
    setOpen(true);
  }, []);
  const { letter, chooseLetter } = useCaptureShortcuts(show);
  const thought = useCapture(() => {
    setSaved(true);
    announceCaptured();
  });

  useEffect(() => {
    if (!saved) {
      return;
    }
    const timer = window.setTimeout(() => {
      setSaved(false);
    }, NOTICE_MS);
    return () => {
      window.clearTimeout(timer);
    };
  }, [saved]);

  return (
    <>
      {children({ open: show, letter })}
      <CaptureNotice words={notice(saved, open, thought.status)} />
      {open && (
        <CaptureDialog
          words={thought.words}
          status={thought.status}
          letter={letter}
          done={saved}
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
