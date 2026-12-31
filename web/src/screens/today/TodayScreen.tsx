import { Suspense, useState, type ComponentType } from "react";

import type { DayEditorProps } from "../../shared/dayEditor";
import { useDocumentTitle } from "../../shared/useDocumentTitle";
import { fullTitle, title, todayIn } from "../../shared/dates";
import { DayBody } from "./DayBody";
import { DayHeader } from "./DayHeader";
import { useDay, type DayState } from "./useDay";
import { Week } from "./Week";
import "./today.css";

interface Props {
  /** A date, or "today". */
  asked: string;
  /** The saved time zone, or this computer's while none is saved. */
  timeZone: string;
  Editor: ComponentType<DayEditorProps>;
}

/** Which days gained or lost their words since the screen opened. */
function useChanged() {
  const [changed, setChanged] = useState<ReadonlyMap<string, boolean>>(
    new Map(),
  );
  const note = (day: string, words: boolean) => {
    setChanged((before) =>
      before.get(day) === words ? before : new Map(before).set(day, words),
    );
  };
  return { changed, note };
}

/** The day on screen: the server's word for "today" wins over this clock. */
function shown(asked: string, state: DayState, today: string): string {
  if (asked !== "today") {
    return asked;
  }
  return state.kind === "ready" ? state.page.day : today;
}

interface PageProps {
  state: DayState;
  onRetry: () => void;
  Editor: ComponentType<DayEditorProps>;
  statusSlot: HTMLElement | null;
  toolbarSlot: HTMLElement | null;
  detailsSlot: HTMLElement | null;
  aboutSlot: HTMLElement | null;
  toolbarOpen: boolean;
  onOpenToolbar: () => void;
  onStored: (day: string, words: boolean) => void;
}

/** The editor, once the page and the places around it are there. */
function Page(props: PageProps) {
  const { state, Editor, statusSlot, toolbarSlot } = props;
  const { detailsSlot, aboutSlot } = props;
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
        onStored={(words) => {
          props.onStored(day, words);
        }}
      />
    </Suspense>
  );
}

export function TodayScreen({ asked, timeZone, Editor }: Props) {
  const { state, retry } = useDay(asked);
  const clock = todayIn(timeZone);
  const day = shown(asked, state, clock);
  const today = asked === "today" ? day : clock;
  const [toolbarOpen, setToolbarOpen] = useState(false);
  // The editor puts "Saved", its toolbar, Details and who may read into these.
  const [statusSlot, setStatusSlot] = useState<HTMLDivElement | null>(null);
  const [toolbarSlot, setToolbarSlot] = useState<HTMLDivElement | null>(null);
  const [detailsSlot, setDetailsSlot] = useState<HTMLDivElement | null>(null);
  const [aboutSlot, setAboutSlot] = useState<HTMLSpanElement | null>(null);
  const { changed, note } = useChanged();
  const heading = title(day, today);
  useDocumentTitle(`${heading} · Sonder`);

  return (
    <main className="note day">
      <DayHeader
        day={day}
        today={today}
        changed={changed}
        onStatusSlot={setStatusSlot}
        onDetailsSlot={setDetailsSlot}
        toolbarOpen={toolbarOpen}
        onToggleToolbar={() => {
          setToolbarOpen(!toolbarOpen);
        }}
      />
      <div ref={setToolbarSlot} className="day-toolbar" />
      <div className="note-writing">
        <div className="note-column">
          <Week day={day} today={today} changed={changed} />
          <h1 className="day-title">{heading}</h1>
          <p className="day-about">
            <span>Journal</span>
            <span ref={setAboutSlot} />
          </p>
          <Page
            state={state}
            onRetry={retry}
            Editor={Editor}
            statusSlot={statusSlot}
            toolbarSlot={toolbarSlot}
            detailsSlot={detailsSlot}
            aboutSlot={aboutSlot}
            toolbarOpen={toolbarOpen}
            onOpenToolbar={() => {
              setToolbarOpen(true);
            }}
            onStored={note}
          />
        </div>
      </div>
    </main>
  );
}
