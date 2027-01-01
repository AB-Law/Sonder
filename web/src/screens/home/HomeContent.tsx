/** The page: loading, failed, or today and the two columns under it. */
import type { ReactNode } from "react";

import type { HomePage } from "../../api/client";
import { PrimaryButton } from "../../shared/PrimaryButton";
import type { Loaded } from "../../shared/useLoad";
import { ConnectionsSection } from "./ConnectionsSection";
import { InboxSection } from "./InboxSection";
import { RecentSection } from "./RecentSection";
import { TodaySection } from "./TodaySection";
import { UnfinishedSection } from "./UnfinishedSection";

interface Props {
  state: Loaded<HomePage>;
  timeZone: string;
  onRetry: () => void;
  newNote: ReactNode;
}

function Failed({ onRetry }: { onRetry: () => void }) {
  return (
    <div role="alert" className="grid justify-items-start gap-3">
      <h2 className="font-writing text-2xl">Home did not load</h2>
      <p>Sonder is not answering. Nothing you wrote is lost.</p>
      <PrimaryButton onClick={onRetry}>Try again</PrimaryButton>
    </div>
  );
}

/** A new writer is told what will appear, instead of seeing empty sections. */
function Welcome() {
  return (
    <div className="mt-8 px-2.5">
      <h2 className="font-writing text-2xl">This fills as you write</h2>
      <p>
        Recent work and unfinished ideas appear here once there is something to
        show.
      </p>
    </div>
  );
}

/** Your writing on the left, and what is waiting for you beside it. */
function Columns({ page, timeZone }: { page: HomePage; timeZone: string }) {
  const empty = page.recent.length === 0 && page.unfinished.ideas.length === 0;
  return (
    <div className="grid content-start gap-x-12 lg:grid-cols-[minmax(0,1.9fr)_minmax(0,1fr)]">
      <div className="min-w-0">
        {empty ? (
          <Welcome />
        ) : (
          <RecentSection
            recent={page.recent}
            calendar={{ today: page.today.day, timeZone }}
          />
        )}
      </div>
      <div className="min-w-0">
        <InboxSection
          listed={page.unfinished.ideas.map((idea) => idea.note_id)}
        />
        <UnfinishedSection first={page.unfinished} />
        <ConnectionsSection />
      </div>
    </div>
  );
}

export function HomeContent({ state, timeZone, onRetry, newNote }: Props) {
  if (state.kind !== "ready") {
    return (
      <>
        <div className="flex justify-end">{newNote}</div>
        {state.kind === "loading" ? (
          <p role="status" className="text-quiet">
            Loading Home…
          </p>
        ) : (
          <Failed onRetry={onRetry} />
        )}
      </>
    );
  }
  return (
    <div>
      <TodaySection today={state.value.today}>{newNote}</TodaySection>
      <Columns page={state.value} timeZone={timeZone} />
    </div>
  );
}
