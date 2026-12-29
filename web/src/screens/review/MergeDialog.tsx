/** "Merge two yourself": keep one found item and add another to it. */
import { useCallback, useState } from "react";

import { CONTROL } from "../../shared/controlStyles";
import { FormDialog } from "../../shared/FormDialog";
import { useLoad } from "../../shared/useLoad";
import { merge, mergeable, type CanMerge } from "./reviewApi";
import { worldName } from "./words";

/** Only one of the same kind, in the same world, can be added. */
function fits(keep: CanMerge, other: CanMerge): boolean {
  return (
    other.entity_id !== keep.entity_id &&
    other.kind === keep.kind &&
    other.world_id === keep.world_id
  );
}

function label({ name, kind, world_name, notes }: CanMerge): string {
  const count = notes === 1 ? "1 note" : `${String(notes)} notes`;
  return `${name} · ${kind} · ${worldName(world_name)} · ${count}`;
}

interface PickProps {
  title: string;
  items: CanMerge[];
  value: string;
  onPick: (id: string) => void;
}

function Pick({ title, items, value, onPick }: PickProps) {
  return (
    <label className="grid gap-1.5 text-sm font-medium">
      {title}
      <select
        className={CONTROL}
        value={value}
        onChange={(event) => {
          onPick(event.target.value);
        }}
      >
        {items.map((item) => (
          <option key={item.entity_id} value={item.entity_id}>
            {label(item)}
          </option>
        ))}
      </select>
    </label>
  );
}

/** The two chosen: at first, the first pair that can be merged. */
function usePair(items: CanMerge[]) {
  const [keepId, setKeep] = useState("");
  const [otherId, setOther] = useState("");
  const usable = items.filter((keep) => items.some((x) => fits(keep, x)));
  const keep = usable.find((x) => x.entity_id === keepId) ?? usable[0];
  const others = keep ? items.filter((x) => fits(keep, x)) : [];
  const other = others.find((x) => x.entity_id === otherId) ?? others[0];
  return { usable, keep, others, other, setKeep, setOther };
}

interface Props {
  onMerged: (keep: CanMerge, other: CanMerge) => Promise<void>;
  onClose: () => void;
}

export function MergeDialog({ onMerged, onClose }: Props) {
  const { state } = useLoad(useCallback(() => mergeable(), []));
  const items = state.kind === "ready" ? state.value : [];
  const { usable, keep, others, other, setKeep, setOther } = usePair(items);

  return (
    <FormDialog
      title="Merge two yourself"
      note="Only things of one kind and world are offered together. Real life and a story are never merged."
      action="Merge"
      onClose={onClose}
      onSave={async () => {
        if (!keep || !other) {
          return "There are no two things to merge.";
        }
        if (!(await merge(keep.entity_id, other.entity_id))) {
          return "They could not be merged. Close this and try again.";
        }
        await onMerged(keep, other);
        return "";
      }}
    >
      {state.kind === "loading" && <p role="status">Loading…</p>}
      {state.kind === "failed" && (
        <p role="alert">
          The list could not be read. Close this and try again.
        </p>
      )}
      {state.kind === "ready" && usable.length === 0 && (
        <p>Nothing AI has found can be merged yet.</p>
      )}
      {keep && other && (
        <>
          <Pick
            title="Keep"
            items={usable}
            value={keep.entity_id}
            onPick={setKeep}
          />
          <Pick
            title="And add to it"
            items={others}
            value={other.entity_id}
            onPick={setOther}
          />
        </>
      )}
    </FormDialog>
  );
}
