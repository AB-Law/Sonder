import { useState } from "react";

import { BUTTON } from "../../../shared/controlStyles";
import { AI_SETTINGS_ADDRESS } from "../../../shared/aiSettingsAddress";
import { PrimaryButton } from "../../../shared/PrimaryButton";
import { monthWords } from "../aiWords";
import { ConfirmDialog } from "./ConfirmDialog";
import { Heading } from "./Heading";
import type { Found, RebuildStatus } from "./rebuildApi";
import { duration } from "./rebuildWords";
import type { Rebuild } from "./useRebuild";

type Reading = Extract<Found, { kind: "reading" }>;

/** Only the computer's own speed is known well enough to say how long is left. */
function timeLeft({ status, options }: Reading): string {
  const { notes, minutes } = options.local;
  if (status.choice !== "local" || notes === 0) {
    return "You can close this page.";
  }
  const left = (status.total ?? 0) - (status.done ?? 0);
  const words = duration(Math.ceil((left * minutes) / notes));
  return `A${words.slice(1)} left. You can close this page.`;
}

function Told({ view }: { view: Reading }) {
  const { state, choice, done = 0, total = 0 } = view.status;
  if (state === "paused_limit") {
    return (
      <p role="status" className="rounded-lg bg-panel px-4 py-3">
        Paused: the monthly limit was reached. What is read so far is kept. It
        goes on when you raise the limit, or on{" "}
        {monthWords(view.spending).resets}.
      </p>
    );
  }
  if (state === "stopped") {
    const who = choice === "cloud" ? "The AI" : "AI on this computer";
    return (
      <p role="alert" className="rounded-lg bg-panel px-4 py-3">
        {who} stopped answering after {done} of {total} notes. Today's results
        are unchanged.
      </p>
    );
  }
  return <p className="text-quiet">{timeLeft(view)}</p>;
}

const TITLES = {
  reading: "Reading your notes",
  paused_limit: "Reading is paused",
  stopped: "Reading stopped",
};

function Choices({
  state,
  rebuild,
}: {
  state: RebuildStatus["state"];
  rebuild: Rebuild;
}) {
  const [asking, setAsking] = useState(false);
  const held = state === "stopped" || state === "paused_limit";

  return (
    <div className="flex flex-wrap items-center gap-2">
      {held && (
        <PrimaryButton onClick={() => void rebuild.goOn()}>
          Go on from here
        </PrimaryButton>
      )}
      {state === "paused_limit" && (
        <a href={AI_SETTINGS_ADDRESS} className={`${BUTTON} flex items-center`}>
          Change the limit
        </a>
      )}
      <button
        type="button"
        className={BUTTON}
        onClick={() => {
          setAsking(true);
        }}
      >
        Cancel
      </button>
      {asking && (
        <ConfirmDialog
          about="cancel"
          onYes={() => rebuild.drop("cancelled")}
          onClose={() => {
            setAsking(false);
          }}
        />
      )}
    </div>
  );
}

export function ReadingView({
  view,
  rebuild,
}: {
  view: Reading;
  rebuild: Rebuild;
}) {
  const { state, done = 0, total = 0 } = view.status;
  const held = state === "stopped" || state === "paused_limit";
  const title = TITLES[held ? state : "reading"];

  return (
    <>
      <Heading focus>{title}</Heading>
      <Told view={view} />
      <p>
        <strong>
          {done} of {total}
        </strong>{" "}
        notes read
      </p>
      <progress
        className="h-2 w-full appearance-none overflow-hidden rounded bg-panel [&::-moz-progress-bar]:bg-accent [&::-webkit-progress-bar]:bg-panel [&::-webkit-progress-value]:bg-accent"
        max={Math.max(total, 1)}
        value={done}
        aria-label="Notes read"
      />
      <p className="text-sm text-quiet">
        You still see today's results. If your computer restarts, reading goes
        on from here.
      </p>
      <Choices state={state} rebuild={rebuild} />
    </>
  );
}
