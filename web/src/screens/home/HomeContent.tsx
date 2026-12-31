/** What is between "New note" and "Sign out": loading, failed or the page. */
import type { HomePage } from "../../api/client";
import { PrimaryButton } from "../../shared/PrimaryButton";
import type { Loaded } from "../../shared/useLoad";
import { ConnectionsSection } from "./ConnectionsSection";
import { RecentSection } from "./RecentSection";
import { TodaySection } from "./TodaySection";
import { UnfinishedSection } from "./UnfinishedSection";

interface Props {
  state: Loaded<HomePage>;
  timeZone: string;
  onRetry: () => void;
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
function Lists({ page, timeZone }: { page: HomePage; timeZone: string }) {
  if (page.recent.length === 0 && page.unfinished.ideas.length === 0) {
    return (
      <div className="mt-8 px-2.5">
        <h2 className="font-writing text-2xl">This fills as you write</h2>
        <p>
          Recent work and unfinished ideas appear here once there is something
          to show.
        </p>
      </div>
    );
  }
  return (
    <>
      <RecentSection
        recent={page.recent}
        calendar={{ today: page.today.day, timeZone }}
      />
      <UnfinishedSection first={page.unfinished} />
    </>
  );
}

export function HomeContent({ state, timeZone, onRetry }: Props) {
  if (state.kind === "loading") {
    return (
      <p role="status" className="text-quiet">
        Loading Home…
      </p>
    );
  }
  if (state.kind === "failed") {
    return <Failed onRetry={onRetry} />;
  }
  return (
    <div>
      <TodaySection today={state.value.today} />
      <Lists page={state.value} timeZone={timeZone} />
      <ConnectionsSection />
    </div>
  );
}
