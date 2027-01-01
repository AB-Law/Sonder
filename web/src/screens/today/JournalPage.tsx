/** The editor, once the page and the places around it are there. */
import { Suspense, type ComponentType } from "react";

import type { DayEditorProps } from "../../shared/dayEditor";
import { fullTitle } from "../../shared/dates";
import { DayBody } from "./DayBody";
import type { DayState } from "./useDay";

export interface Slots {
  statusSlot: HTMLElement | null;
  toolbarSlot: HTMLElement | null;
  detailsSlot: HTMLElement | null;
  aboutSlot: HTMLElement | null;
}

interface Props {
  state: DayState;
  onRetry: () => void;
  Editor: ComponentType<DayEditorProps>;
  slots: Slots;
  toolbarOpen: boolean;
  onOpenToolbar: () => void;
}

/** The calendar reads the text again itself, so nothing is told here. */
function stored(): void {
  return;
}

export function JournalPage(props: Props) {
  const { state, Editor, slots } = props;
  const { statusSlot, toolbarSlot, detailsSlot, aboutSlot } = slots;
  const loading = (
    <DayBody state={{ kind: "loading" }} onRetry={props.onRetry} />
  );

  if (state.kind !== "ready") {
    return <DayBody state={state} onRetry={props.onRetry} />;
  }
  if (!statusSlot || !toolbarSlot || !detailsSlot || !aboutSlot) {
    return loading;
  }
  const { day, note } = state.page;
  return (
    <Suspense fallback={loading}>
      <Editor
        key={note.version.id}
        noteId={note.version.note_id}
        day={fullTitle(day)}
        versionId={note.version.id}
        content={note.version.content}
        statusSlot={statusSlot}
        toolbarSlot={toolbarSlot}
        detailsSlot={detailsSlot}
        aboutSlot={aboutSlot}
        toolbarOpen={props.toolbarOpen}
        onOpenToolbar={props.onOpenToolbar}
        onStored={stored}
      />
    </Suspense>
  );
}
