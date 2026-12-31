/** Settings, AI: this computer, keys, the cloud model, the limit and jobs. */
import { PrimaryButton } from "../../shared/PrimaryButton";
import { SettingsTabs } from "../../shared/SettingsTabs";
import { useDocumentTitle } from "../../shared/useDocumentTitle";
import { AgainSection } from "./AgainSection";
import type { Everything } from "./aiSettingsApi";
import { Banners } from "./Banners";
import { CloudChoice } from "./CloudChoice";
import { JobsSection, waitingFor } from "./JobsSection";
import { KeysSection } from "./KeysSection";
import { LimitSection } from "./LimitSection";
import { LocalSection } from "./LocalSection";
import { useAiSettings } from "./useAiSettings";
import { ViewsSection } from "./ViewsSection";

const HEADING = "font-display text-[44px] leading-none";

type Controls = ReturnType<typeof useAiSettings>;

function Ready({ value, controls }: { value: Everything; controls: Controls }) {
  const { settings, spending, local, jobs } = value;
  const { change, refresh } = controls;
  const hasKey = settings.keys.length > 0;

  return (
    <>
      <h1 className={HEADING}>AI</h1>
      <p className="text-quiet">
        Journal and Inbox text stays on this computer unless you allow one page
        at a time.
      </p>
      <Banners {...value} />
      {/* A saved change starts the form again from what was stored. */}
      {/* A hosted server's own model is not yours to choose. */}
      {local.can_choose !== false && (
        <LocalSection
          key={JSON.stringify(local)}
          local={local}
          change={change}
        />
      )}
      <KeysSection keys={settings.keys} change={change} refresh={refresh} />
      {hasKey && (
        <>
          <CloudChoice settings={settings} change={change} />
          <LimitSection spending={spending} change={change} />
        </>
      )}
      <ViewsSection change={change} />
      <AgainSection />
      <JobsSection
        jobs={jobs}
        waiting={waitingFor(local, spending)}
        change={change}
      />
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
