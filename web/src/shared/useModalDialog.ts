/** A dialog that is open for as long as it is rendered. */
import { useCallback, useEffect, useRef, type SyntheticEvent } from "react";

/**
 * A browser says a dialog closed a moment after it has. In that moment the next
 * thing pressed was lost: the last dialog's news shut the new one, or took the
 * keyboard away. So `onClose` is told in the same step as the closing.
 */
export function useModalDialog(onClose: () => void) {
  const ref = useRef<HTMLDialogElement>(null);
  const told = useRef(false);

  useEffect(() => {
    ref.current?.showModal();
  }, []);

  const tell = useCallback(() => {
    if (!told.current) {
      told.current = true;
      onClose();
    }
  }, [onClose]);

  const close = useCallback(() => {
    const dialog = ref.current;
    if (dialog) {
      dialog.close();
      tell();
    }
  }, [tell]);

  /** Escape. A file field inside sends this event too, which is not ours. */
  const onCancel = useCallback(
    (event: SyntheticEvent) => {
      if (event.target === event.currentTarget) {
        event.preventDefault();
        close();
      }
    },
    [close],
  );

  // A browser may close a dialog without asking, so its own news still counts.
  return { close, dialogProps: { ref, onCancel, onClose: tell } };
}
