import { useState } from "react";

import type { Space } from "../../api/client";
import { CONTROL } from "../../shared/controlStyles";
import { FormDialog } from "../../shared/FormDialog";
import { storableText } from "../../shared/storable";
import { About } from "./About";
import { Kinds } from "./Kinds";
import { MAX_KINDS, withKind } from "./kindNames";
import { SettingSwitch } from "./SettingSwitch";
import { createSpace } from "./spacesApi";

interface Props {
  onMade: (space: Space) => void;
  onClose: () => void;
}

const OFF = { separate: false, timeline: false, status: false };

function useNewSpace(onMade: (space: Space) => void) {
  // One ID for this form, so a second try cannot make a second space.
  const [id] = useState(() => crypto.randomUUID());
  const [name, setName] = useState("");
  const [about, setAbout] = useState("");
  const [kinds, setKinds] = useState<string[]>([]);
  const [typed, setTyped] = useState("");
  const [on, setOn] = useState(OFF);

  async function save(): Promise<string> {
    const words = storableText(name).trim();
    if (!words) {
      return "Give it a name first.";
    }
    // A kind still in its box is meant too.
    const all = withKind(kinds, typed);
    if (all.length > MAX_KINDS) {
      return `A new space takes up to ${String(MAX_KINDS)} kinds.`;
    }
    const space = await createSpace({
      id,
      name: words,
      template: "blank",
      description: storableText(about).trim(),
      kinds: all,
      keep_separate: on.separate,
      switches: { status: on.status, timeline: on.timeline },
    });
    if (space === null) {
      return "The space could not be made. Try again.";
    }
    onMade(space);
    return "";
  }

  return {
    ...{ name, setName, about, setAbout, typed, setTyped, on, save },
    kinds: kinds.map((kind) => ({ key: kind, name: kind })),
    add: () => {
      setKinds(withKind(kinds, typed));
      setTyped("");
    },
    remove: (gone: string) => {
      setKinds(kinds.filter((kind) => kind !== gone));
    },
    flip: (key: keyof typeof OFF) => {
      setOn({ ...on, [key]: !on[key] });
    },
  };
}

function Switches({ form }: { form: ReturnType<typeof useNewSpace> }) {
  const switches = [
    {
      key: "separate",
      name: "Keep separate",
      meaning:
        "For made-up worlds: its names and facts never mix with your real notes. This cannot be turned off later.",
    },
    { key: "timeline", name: "Timeline", meaning: "Put events in order." },
    {
      key: "status",
      name: "Status labels",
      meaning: "Mark notes draft, canon or discarded.",
    },
  ] as const;
  return (
    <div className="grid gap-3 border-t border-line pt-4">
      {switches.map((each) => (
        <SettingSwitch
          key={each.key}
          name={each.name}
          meaning={each.meaning}
          checked={form.on[each.key]}
          stuck={false}
          onPress={() => {
            form.flip(each.key);
          }}
        />
      ))}
    </div>
  );
}

/** Sets up a new space: its name, what it is about and what it holds. */
export function NewSpaceDialog({ onMade, onClose }: Props) {
  const form = useNewSpace(onMade);

  return (
    <FormDialog
      title="New space"
      wide
      action="Create space"
      onSave={form.save}
      onClose={onClose}
    >
      <label className="grid gap-1.5 text-sm font-semibold">
        Name
        <input
          className={CONTROL}
          maxLength={100}
          value={form.name}
          onChange={(event) => {
            form.setName(event.target.value);
          }}
        />
      </label>
      <About value={form.about} onChange={form.setAbout} />
      <Kinds
        kinds={form.kinds}
        typed={form.typed}
        onType={form.setTyped}
        onAdd={form.add}
        onRemove={(kind) => {
          form.remove(kind.key);
        }}
      />
      <Switches form={form} />
    </FormDialog>
  );
}
