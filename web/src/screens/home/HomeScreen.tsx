/**
 * Home, at the start address "/": today's page, recent work and unfinished
 * ideas, after the design in docs/design/screens/home.
 */
import { useCallback } from "react";

import { openNewNote } from "../../shared/noteAddress";
import { PrimaryButton } from "../../shared/PrimaryButton";
import { useDocumentTitle } from "../../shared/useDocumentTitle";
import { useLoad } from "../../shared/useLoad";
import { useOnline } from "../../shared/useOnline";
import { HomeContent } from "./HomeContent";
import { readHome } from "./homeApi";
import { SignOut } from "./SignOut";

interface Props {
  email: string;
  timeZone: string;
  /** False while the time zone, which says what day it is, is being read. */
  ready: boolean;
  onSignedOut: () => void;
}

const WAIT = () => new Promise<never>(() => undefined);

export function HomeScreen({ email, timeZone, ready, onSignedOut }: Props) {
  useDocumentTitle("Home · Sonder");
  const read = useCallback(() => readHome(email), [email]);
  const { state, retry } = useLoad(ready ? read : WAIT);
  const online = useOnline();

  return (
    <main className="arrive mx-auto grid w-full max-w-200 content-start gap-4 px-5 py-9">
      <h1 className="sr-only">Home</h1>
      <div className="flex justify-end">
        <PrimaryButton onClick={openNewNote}>New note</PrimaryButton>
      </div>
      {!online && (
        <p
          role="status"
          className="rounded-[10px] border border-line px-3.5 py-3"
        >
          Sonder is offline. This page may be out of date; today’s page still
          takes writing.
        </p>
      )}
      <HomeContent state={state} timeZone={timeZone} onRetry={retry} />
      <SignOut onSignedOut={onSignedOut} />
    </main>
  );
}
