/**
 * The review queue (/#review): AI asks before it joins two things, one question
 * at a time. After docs/design/screens/ai/review.html.
 */
import { useState } from "react";

import { BUTTON, CHOSEN } from "../../shared/controlStyles";
import { PrimaryButton } from "../../shared/PrimaryButton";
import { useDocumentTitle } from "../../shared/useDocumentTitle";
import { DecidedList } from "./DecidedList";
import { MergeDialog } from "./MergeDialog";
import { ToDecide } from "./ToDecide";
import { useReview, type Queue } from "./useReview";
import "./review.css";

type Tab = "waiting" | "decided";

interface TabsProps {
  tab: Tab;
  left: number;
  onTab: (tab: Tab) => void;
  onMerge: () => void;
}

function Tabs({ tab, left, onTab, onMerge }: TabsProps) {
  const look = `min-h-11 cursor-pointer rounded-lg px-3.5 text-sm font-medium ${CHOSEN}`;
  return (
    <nav className="flex flex-wrap items-center gap-2" aria-label="Review">
      <button
        type="button"
        className={look}
        aria-pressed={tab === "waiting"}
        onClick={() => {
          onTab("waiting");
        }}
      >
        To decide ({left})
      </button>
      <button
        type="button"
        className={look}
        aria-pressed={tab === "decided"}
        onClick={() => {
          onTab("decided");
        }}
      >
        Decided
      </button>
      <button type="button" className={`${BUTTON} ml-auto`} onClick={onMerge}>
        Merge two yourself
      </button>
    </nav>
  );
}

function Ready({ queue }: { queue: Queue }) {
  const [tab, setTab] = useState<Tab>("waiting");
  const [merging, setMerging] = useState(false);
  const [merged, setMerged] = useState("");

  return (
    <>
      <Tabs
        tab={tab}
        left={queue.waiting.length}
        onTab={(chosen) => {
          setMerged("");
          setTab(chosen);
        }}
        onMerge={() => {
          setMerged("");
          setMerging(true);
        }}
      />
      {tab === "waiting" ? (
        <ToDecide queue={queue} />
      ) : (
        <DecidedList decided={queue.decided} onChanged={queue.refresh} />
      )}
      <p role="status" className="text-sm text-quiet">
        {merged}
      </p>
      {merging && (
        <MergeDialog
          onMerged={async (keep, other) => {
            await queue.refresh();
            setMerged(
              `Merged “${other.name}” into “${keep.name}”. You can split them under Decided.`,
            );
          }}
          onClose={() => {
            setMerging(false);
          }}
        />
      )}
    </>
  );
}

export function ReviewScreen() {
  useDocumentTitle("Review · Sonder");
  const queue = useReview();
  const { state, retry } = queue;

  return (
    <main className="arrive mx-auto grid w-full max-w-180 content-start gap-5 px-5 py-9">
      {state.kind === "failed" ? (
        <div role="alert" className="grid justify-items-start gap-3">
          <h1 className="font-display text-[44px] leading-none">
            Review did not open
          </h1>
          <p>Sonder is not answering. Your notes and answers are unchanged.</p>
          <PrimaryButton onClick={retry}>Try again</PrimaryButton>
        </div>
      ) : (
        <>
          <h1 className="font-display text-[44px] leading-none">Review</h1>
          <p className="text-quiet">
            AI asks here before it joins two things. Nothing changes until you
            answer.
          </p>
          {state.kind === "loading" ? (
            <p role="status" className="text-quiet">
              Loading what to review…
            </p>
          ) : (
            <Ready queue={queue} />
          )}
        </>
      )}
    </main>
  );
}
