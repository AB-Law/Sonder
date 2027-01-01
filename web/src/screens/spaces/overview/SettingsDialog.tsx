import { useState, type SyntheticEvent } from "react";

import type { OverviewBlock, Space } from "../../../api/client";
import { BUTTON, CONTROL } from "../../../shared/controlStyles";
import { PrimaryButton } from "../../../shared/PrimaryButton";
import { useModalDialog } from "../../../shared/useModalDialog";
import { About } from "../About";
import { SettingSwitch } from "../SettingSwitch";
import { SpaceKinds } from "./SpaceKinds";
import type { Settings } from "./useSettings";

interface Props {
  space: Space;
  blocks: OverviewBlock[];
  settings: Settings;
  onSeparate: () => void;
  onRemove: () => void;
  onClose: () => void;
}

function Switches({ space, settings, onSeparate }: Props) {
  const on = { status: false, timeline: false, ...space.switches };
  return (
    <>
      <SettingSwitch
        name="Keep separate"
        meaning={
          space.kept_separate
            ? "Its names and facts never mix with your other notes. This cannot be turned off."
            : "Its names and facts never mix with your other notes."
        }
        checked={space.kept_separate === true}
        stuck={space.kept_separate === true}
        onPress={onSeparate}
      />
      <SettingSwitch
        name="Status labels"
        meaning="Mark each note draft, canon or discarded. Turning it off keeps them."
        checked={on.status}
        stuck={false}
        onPress={() => void settings.flip({ ...on, status: !on.status })}
      />
      <SettingSwitch
        name="Timeline"
        meaning="Put this space's events in order. Turning it off keeps them."
        checked={on.timeline}
        stuck={false}
        onPress={() => void settings.flip({ ...on, timeline: !on.timeline })}
      />
    </>
  );
}

function useWords(space: Space) {
  const [name, setName] = useState(space.name);
  const [about, setAbout] = useState(space.description ?? "");
  return { name, setName, about, setAbout };
}

interface WordsProps {
  settings: Settings;
  words: ReturnType<typeof useWords>;
}

/** The space's name and description, each stored once it is left. */
function Words({ settings, words }: WordsProps) {
  return (
    <>
      <label className="grid gap-1.5 text-sm font-semibold">
        Name
        <input
          className={CONTROL}
          maxLength={100}
          value={words.name}
          onChange={(event) => {
            words.setName(event.target.value);
          }}
          onBlur={() => void settings.rename(words.name)}
        />
      </label>
      <About
        value={words.about}
        onChange={words.setAbout}
        onBlur={() => void settings.describe(words.about)}
      />
    </>
  );
}

/** What the space is and holds. Each change is stored as it is made. */
export function SettingsDialog(props: Props) {
  const { space, settings, onRemove, onClose } = props;
  const { close, dialogProps } = useModalDialog(onClose);
  const words = useWords(space);

  async function done(event: SyntheticEvent) {
    event.preventDefault();
    const named = await settings.rename(words.name);
    if (named && (await settings.describe(words.about))) {
      close();
    }
  }

  return (
    <dialog
      {...dialogProps}
      aria-labelledby="settings-name"
      className="m-auto w-[min(34rem,calc(100%-2rem))] rounded-xl border border-line bg-page p-5 text-ink backdrop:bg-black/50"
    >
      <form className="grid gap-4" onSubmit={(event) => void done(event)}>
        <h2 id="settings-name" className="font-writing text-2xl">
          Space settings
        </h2>
        <Words settings={settings} words={words} />
        <SpaceKinds blocks={props.blocks} settings={settings} />
        <Switches {...props} />
        {settings.problem && (
          <p role="alert" className="text-sm font-medium text-danger">
            {settings.problem}
          </p>
        )}
        <div className="flex items-center justify-between gap-2">
          <button
            type="button"
            className={`${BUTTON} text-danger`}
            onClick={onRemove}
          >
            Remove space
          </button>
          <PrimaryButton>Done</PrimaryButton>
        </div>
      </form>
    </dialog>
  );
}
