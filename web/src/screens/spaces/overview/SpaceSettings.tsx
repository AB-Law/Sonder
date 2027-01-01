import { useState } from "react";

import type { OverviewBlock, SharedNote, Space } from "../../../api/client";
import { BUTTON } from "../../../shared/controlStyles";
import { FormDialog } from "../../../shared/FormDialog";
import { SPACES_ADDRESS } from "../../../shared/spacesAddress";
import type { Overview } from "./overviewApi";
import { keepSeparate, removeSpace } from "./settingsApi";
import { SettingsDialog } from "./SettingsDialog";
import { SplitDialog } from "./SplitDialog";
import { useSettings, type Settings } from "./useSettings";

type View =
  | { kind: "shut" | "settings" | "separate" | "remove" }
  | { kind: "split"; notes: SharedNote[] };

interface DialogProps {
  space: Space;
  blocks: OverviewBlock[];
  settings: Settings;
  view: View;
  show: (view: View) => void;
  /** Shuts the dialog that closed, unless another has taken its place. */
  shut: (kind: View["kind"]) => void;
}

/** Asks before a change that cannot be taken back. */
function Confirm({ space, settings, view, show, shut }: DialogProps) {
  async function separate(): Promise<string> {
    const shared = await keepSeparate(space.id);
    if (shared === null) {
      return "That was not saved. Try again.";
    }
    await settings.reread();
    if (shared.length > 0) {
      show({ kind: "split", notes: shared });
    }
    return "";
  }

  async function remove(): Promise<string> {
    const problem = await removeSpace(space.id);
    if (!problem) {
      window.location.hash = SPACES_ADDRESS;
    }
    return problem;
  }

  if (view.kind === "separate") {
    return (
      <FormDialog
        title="Keep this space separate?"
        note="This cannot be turned off again."
        action="Keep separate"
        onSave={separate}
        onClose={() => {
          shut("separate");
        }}
      >
        <p>Its names and facts will never mix with your other notes.</p>
      </FormDialog>
    );
  }
  if (view.kind !== "remove") {
    return null;
  }
  return (
    <FormDialog
      title="Remove this space?"
      note="Only the space goes. Its notes stay in your Library."
      action="Remove space"
      warning
      onSave={remove}
      onClose={() => {
        shut("remove");
      }}
    >
      <p className="wrap-anywhere">{space.name}</p>
    </FormDialog>
  );
}

/** The dialog that is open, if one is. */
function Dialogs(props: DialogProps) {
  const { space, settings, view, show, shut } = props;
  if (view.kind === "settings") {
    return (
      <SettingsDialog
        space={space}
        blocks={props.blocks}
        settings={settings}
        onSeparate={() => {
          show({ kind: "separate" });
        }}
        onRemove={() => {
          show({ kind: "remove" });
        }}
        onClose={() => {
          shut("settings");
        }}
      />
    );
  }
  if (view.kind === "split") {
    return (
      <SplitDialog
        spaceId={space.id}
        notes={view.notes}
        onSplit={settings.reread}
        onClose={() => {
          shut("split");
        }}
      />
    );
  }
  return <Confirm {...props} />;
}

interface Props {
  space: Space;
  blocks: OverviewBlock[];
  online: boolean;
  onStored: (fresh: Overview) => void;
}

/** The "Space settings" button and what it opens, one dialog at a time. */
export function SpaceSettings(props: Props) {
  const { space, blocks, online, onStored } = props;
  const [view, setView] = useState<View>({ kind: "shut" });
  const settings = useSettings(space, onStored);

  function shut(kind: View["kind"]) {
    setView((now) => (now.kind === kind ? { kind: "shut" } : now));
    document.getElementById("space-settings")?.focus();
  }

  return (
    <>
      <button
        id="space-settings"
        type="button"
        className={`${BUTTON} aria-disabled:cursor-default aria-disabled:opacity-55`}
        aria-disabled={!online}
        onClick={() => {
          if (online) {
            settings.forget();
            setView({ kind: "settings" });
          }
        }}
      >
        Space settings
      </button>
      <Dialogs
        space={space}
        blocks={blocks}
        settings={settings}
        view={view}
        show={setView}
        shut={shut}
      />
    </>
  );
}
