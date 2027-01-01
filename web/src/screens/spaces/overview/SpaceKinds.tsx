/** The kinds in Space settings. Adding or removing one is stored at once. */
import { useState } from "react";

import type { OverviewBlock } from "../../../api/client";
import { storableText } from "../../../shared/storable";
import { Kinds } from "../Kinds";
import type { Settings } from "./useSettings";

interface Props {
  blocks: OverviewBlock[];
  settings: Settings;
}

export function SpaceKinds({ blocks, settings }: Props) {
  const [typed, setTyped] = useState("");

  async function add() {
    const name = storableText(typed).trim();
    setTyped("");
    if (name && !(await settings.addKind(name))) {
      setTyped(name);
    }
  }

  return (
    <Kinds
      kinds={blocks.map((block) => ({
        key: block.note_type_id,
        name: block.type_name,
      }))}
      typed={typed}
      onType={setTyped}
      onAdd={() => void add()}
      onRemove={(kind) => void settings.removeKind(kind.key)}
    />
  );
}
