import {
  useEffect,
  useId,
  useRef,
  useState,
  type ReactNode,
  type SyntheticEvent,
} from "react";

import { PrimaryButton } from "./PrimaryButton";
import { BUTTON } from "./controlStyles";

interface Props {
  title: string;
  note: string;
  action: string;
  children: ReactNode;
  /** Answers what is wrong, or "" when it was stored. */
  onSave: () => Promise<string>;
  onClose: () => void;
  /** What the button that changes nothing says. */
  cancel?: string;
  /** A warning, which is read out as soon as it opens. */
  warning?: boolean;
}

/** A small form over the page. It opens as soon as it is rendered. */
export function FormDialog(props: Props) {
  const { title, note, action, children, onSave, onClose } = props;
  const dialog = useRef<HTMLDialogElement>(null);
  const [problem, setProblem] = useState("");
  const [busy, setBusy] = useState(false);
  const id = useId();

  useEffect(() => {
    dialog.current?.showModal();
  }, []);

  async function submit(event: SyntheticEvent) {
    event.preventDefault();
    if (busy) {
      return;
    }
    setBusy(true);
    const wrong = await onSave();
    setBusy(false);
    setProblem(wrong);
    if (!wrong) {
      dialog.current?.close();
    }
  }

  return (
    <dialog
      ref={dialog}
      role={props.warning ? "alertdialog" : undefined}
      aria-labelledby={id}
      onClose={onClose}
      className="m-auto w-[min(26rem,calc(100%-2rem))] rounded-xl border border-line bg-page p-5 text-ink backdrop:bg-black/50"
    >
      <form className="grid gap-4" onSubmit={(event) => void submit(event)}>
        <h2 id={id} className="font-writing text-2xl">
          {title}
        </h2>
        {children}
        {problem && (
          <p role="alert" className="text-sm font-medium text-danger">
            {problem}
          </p>
        )}
        <p className="text-sm text-quiet">{note}</p>
        <div className="flex justify-end gap-2">
          <button
            type="button"
            className={BUTTON}
            onClick={() => dialog.current?.close()}
          >
            {props.cancel ?? "Cancel"}
          </button>
          <PrimaryButton busy={busy}>{action}</PrimaryButton>
        </div>
      </form>
    </dialog>
  );
}
