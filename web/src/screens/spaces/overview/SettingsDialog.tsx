import { useEffect, useRef, useState, type SyntheticEvent } from "react";

import type { Space } from "../../../api/client";
import { BUTTON, CONTROL } from "../../../shared/controlStyles";
import { PrimaryButton } from "../../../shared/PrimaryButton";
import { SettingSwitch } from "./SettingSwitch";
import type { Settings } from "./useSettings";

interface Props {
  space: Space;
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
        meaning="Mark each note draft, canon or discarded. The labels are coming later."
        checked={on.status}
        stuck={false}
        onPress={() => void settings.flip({ ...on, status: !on.status })}
      />
      <SettingSwitch
        name="Timeline"
        meaning="Put this space's events in order. Its screen is coming later."
        checked={on.timeline}
        stuck={false}
        onPress={() => void settings.flip({ ...on, timeline: !on.timeline })}
      />
    </>
  );
}

/** The space's name and switches. Each change is stored as it is made. */
export function SettingsDialog(props: Props) {
  const { space, settings, onRemove, onClose } = props;
  const dialog = useRef<HTMLDialogElement>(null);
  const [name, setName] = useState(space.name);

  useEffect(() => {
    dialog.current?.showModal();
  }, []);

  async function done(event: SyntheticEvent) {
    event.preventDefault();
    if (await settings.rename(name)) {
      dialog.current?.close();
    }
  }

  return (
    <dialog
      ref={dialog}
      aria-labelledby="settings-name"
      onClose={onClose}
      className="m-auto w-[min(26rem,calc(100%-2rem))] rounded-xl border border-line bg-page p-5 text-ink backdrop:bg-black/50"
    >
      <form className="grid gap-4" onSubmit={(event) => void done(event)}>
        <h2 id="settings-name" className="font-writing text-2xl">
          Space settings
        </h2>
        <label className="grid gap-1.5 text-sm font-semibold">
          Name
          <input
            className={CONTROL}
            maxLength={100}
            value={name}
            onChange={(event) => {
              setName(event.target.value);
            }}
            onBlur={() => void settings.rename(name)}
          />
        </label>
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
