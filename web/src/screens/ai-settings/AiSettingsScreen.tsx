/** Settings, AI: where it runs, then only that choice's settings. */
import { PrimaryButton } from "../../shared/PrimaryButton";
import { SettingsTabs } from "../../shared/SettingsTabs";
import { useDocumentTitle } from "../../shared/useDocumentTitle";
import { AgainSection } from "./AgainSection";
import type { Everything } from "./aiSettingsApi";
import { Banners } from "./Banners";
import { CloudSection } from "./CloudSection";
import { JobsSection, waitingFor } from "./JobsSection";
import { LocalSection } from "./LocalSection";
import { PrivateSection } from "./PrivateSection";
import { useAiSettings } from "./useAiSettings";
import { ViewsSection } from "./ViewsSection";
import { WhereSection } from "./WhereSection";
import { WHERE_WORDS } from "./whereWords";

const HEADING = "font-display text-[44px] leading-none";

type Controls = ReturnType<typeof useAiSettings>;

function Ready({ value, controls }: { value: Everything; controls: Controls }) {
  const { settings, local, jobs } = value;
  const { change, refresh } = controls;
  const runsOn = settings.runs_on;
  const canChoose = settings.can_choose_where !== false;

  return (
    <>
      <h1 className={HEADING}>AI</h1>
      {/* A hosted server has only the companies, so there is no choice. */}
      {canChoose && <WhereSection runsOn={runsOn} change={change} />}
      <p>{WHERE_WORDS[runsOn]}</p>
      <Banners {...value} />
      {/* A saved change starts the form again from what was stored. */}
      {runsOn === "computer" ? (
        <LocalSection
          key={JSON.stringify(local)}
          title="Model on this computer"
          runsOn={runsOn}
          local={local}
          change={change}
        />
      ) : (
        <>
          <CloudSection value={value} change={change} refresh={refresh} />
          <PrivateSection settings={settings} local={local} change={change} />
        </>
      )}
      <div className="mt-2 grid gap-4">
        <ViewsSection change={change} />
        <AgainSection />
        <JobsSection jobs={jobs} waiting={waitingFor(value)} change={change} />
      </div>
      <p role="status" className="min-h-6 text-quiet">
        {controls.said}
      </p>
    </>
  );
}

function Body({ controls }: { controls: Controls }) {
  const { state, retry } = controls;

  if (state.kind === "loading") {
    return (
      <p role="status" className="text-quiet">
        Loading AI settings…
      </p>
    );
  }
  if (state.kind === "failed") {
    return (
      <div role="alert" className="grid justify-items-start gap-3">
        <h1 className={HEADING}>AI settings did not open</h1>
        <p>Sonder is not answering. Your keys and notes are unchanged.</p>
        <PrimaryButton onClick={retry}>Try again</PrimaryButton>
      </div>
    );
  }
  return <Ready value={state.value} controls={controls} />;
}

export function AiSettingsScreen() {
  useDocumentTitle("AI settings · Sonder");
  const controls = useAiSettings();

  return (
    <main className="arrive mx-auto grid w-full max-w-190 content-start gap-6 px-5 py-9">
      <SettingsTabs current="ai" />
      <Body controls={controls} />
    </main>
  );
}
