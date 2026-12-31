import { HOME_ADDRESS } from "../../session/address";
import type { PreferencesControls } from "../../session/usePreferences";
import { Notice } from "../../shared/Notice";
import { PrimaryButton } from "../../shared/PrimaryButton";
import { SettingsTabs } from "../../shared/SettingsTabs";
import { useDocumentTitle } from "../../shared/useDocumentTitle";
import { PreferencesForm } from "./PreferencesForm";
import { YourData } from "./YourData";

function Body({ controls }: { controls: PreferencesControls }) {
  const { state, retry, save } = controls;

  switch (state.kind) {
    case "loading":
      return (
        <p role="status" className="text-quiet">
          Loading your preferences…
        </p>
      );
    case "failed":
      return (
        <>
          <Notice>Your preferences could not be loaded.</Notice>
          <PrimaryButton onClick={retry}>Try again</PrimaryButton>
        </>
      );
    case "ready":
      return <PreferencesForm saved={state.preferences} onSave={save} />;
  }
}

export function PreferencesScreen({
  controls,
}: {
  controls: PreferencesControls;
}) {
  useDocumentTitle("Preferences · Sonder");

  return (
    <main className="arrive mx-auto grid max-w-110 content-start gap-6 px-5 py-9">
      <a
        href={HOME_ADDRESS}
        className="flex min-h-11 items-center justify-self-start text-accent underline"
      >
        Back to Sonder
      </a>
      <SettingsTabs current="general" />
      <h1 className="font-display text-[44px] leading-none tracking-tight">
        Preferences
      </h1>
      <Body controls={controls} />
      <YourData />
    </main>
  );
}
