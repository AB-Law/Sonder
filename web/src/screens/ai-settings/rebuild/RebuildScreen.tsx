/**
 * Settings, AI, read everything again (/#preferences/ai/rebuild): start, watch,
 * compare, then keep one set. See README.md.
 */
import { REVIEW_ADDRESS } from "../../../shared/reviewAddress";
import { PRIMARY } from "../../../shared/primaryStyle";
import { PrimaryButton } from "../../../shared/PrimaryButton";
import { SettingsTabs } from "../../../shared/SettingsTabs";
import { useDocumentTitle } from "../../../shared/useDocumentTitle";
import { CompareView } from "./CompareView";
import { Heading } from "./Heading";
import { ReadingView } from "./ReadingView";
import { counted } from "./rebuildWords";
import { StartView } from "./StartView";
import { useRebuild, type Rebuild, type View } from "./useRebuild";

function Accepted({ view }: { view: Extract<View, { kind: "accepted" }> }) {
  const { answers, questions } = view;
  return (
    <>
      <Heading focus>You are using the new results</Heading>
      <p className="text-quiet">
        {answers > 0 && `Your ${counted(answers, "answer")} came with them. `}
        {counted(questions, "question")} {questions === 1 ? "is" : "are"}{" "}
        waiting for you.
      </p>
      <a href={REVIEW_ADDRESS} className={`${PRIMARY} justify-self-start`}>
        Open Review
      </a>
    </>
  );
}

function Body({ rebuild }: { rebuild: Rebuild }) {
  const { view } = rebuild;
  switch (view.kind) {
    case "loading":
      return (
        <p role="status" className="text-quiet">
          Loading…
        </p>
      );
    case "failed":
      return (
        <div role="alert" className="grid justify-items-start gap-3">
          <Heading focus={false}>This did not open</Heading>
          <p>Sonder is not answering. Today's results are unchanged.</p>
          <PrimaryButton onClick={rebuild.retry}>Try again</PrimaryButton>
        </div>
      );
    case "start":
      return (
        <StartView
          options={view.options}
          ended={rebuild.ended}
          onStart={rebuild.start}
        />
      );
    case "reading":
      return <ReadingView view={view} rebuild={rebuild} />;
    case "compare":
      return <CompareView view={view} rebuild={rebuild} />;
    case "accepted":
      return <Accepted view={view} />;
  }
}

export function RebuildScreen() {
  useDocumentTitle("Read everything again · Sonder");
  const rebuild = useRebuild();

  return (
    <main className="arrive mx-auto grid w-full max-w-190 content-start gap-5 px-5 py-9">
      <SettingsTabs current="ai" />
      <Body rebuild={rebuild} />
      <p role="alert" className="text-sm font-medium text-danger">
        {rebuild.problem}
      </p>
    </main>
  );
}
