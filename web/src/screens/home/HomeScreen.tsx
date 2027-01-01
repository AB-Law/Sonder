/**
 * Home, at the start address "/": today's page, recent work and unfinished
 * ideas, after the design in docs/design/screens/home.
 */
import { useCallback } from "react";

import { BUTTON } from "../../shared/controlStyles";
import { openNewNote } from "../../shared/noteAddress";
import { WIDE_PAGE } from "../../shared/pageStyle";
import { useDocumentTitle } from "../../shared/useDocumentTitle";
import { useLoad } from "../../shared/useLoad";
import { useOnline } from "../../shared/useOnline";
import { HomeContent } from "./HomeContent";
import { readHome } from "./homeApi";

interface Props {
  email: string;
  timeZone: string;
  /** False while the time zone, which says what day it is, is being read. */
  ready: boolean;
}

const WAIT = () => new Promise<never>(() => undefined);

export function HomeScreen({ email, timeZone, ready }: Props) {
  useDocumentTitle("Home · Sonder");
  const read = useCallback(() => readHome(email), [email]);
  const { state, retry } = useLoad(ready ? read : WAIT);
  const online = useOnline();

  return (
    <main className={WIDE_PAGE}>
      <h1 className="sr-only">Home</h1>
      {!online && (
        <p
          role="status"
          className="rounded-[10px] border border-line px-3.5 py-3"
        >
          Sonder is offline. This page may be out of date; today’s page still
          takes writing.
        </p>
      )}
      <HomeContent
        state={state}
        timeZone={timeZone}
        onRetry={retry}
        newNote={
          <button
            type="button"
            className={`${BUTTON} min-h-12`}
            onClick={openNewNote}
          >
            New note
          </button>
        }
      />
    </main>
  );
}
