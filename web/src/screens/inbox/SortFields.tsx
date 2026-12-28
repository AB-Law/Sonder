import { CONTROL } from "../../shared/controlStyles";
import { allGroups, type Group } from "../../shared/groupApi";
import { allTypes } from "../../shared/typeApi";
import { useLoad } from "../../shared/useLoad";
import type { Choice } from "./inboxApi";

const LABEL = "grid gap-1.5 text-sm font-semibold";

async function readChoices() {
  const [types, collections] = await Promise.all([
    allTypes(),
    allGroups("collections"),
  ]);
  return types && collections ? { types, collections } : null;
}

interface PickProps {
  label: string;
  none: string;
  options: Pick<Group, "id" | "name">[];
  value: string;
  onPick: (id: string) => void;
}

function Choose({ label, none, options, value, onPick }: PickProps) {
  return (
    <label className={LABEL}>
      {label}
      <select
        className={CONTROL}
        value={value}
        onChange={(event) => {
          onPick(event.target.value);
        }}
      >
        <option value="">{none}</option>
        {options.map(({ id, name }) => (
          <option key={id} value={id}>
            {name}
          </option>
        ))}
      </select>
    </label>
  );
}

interface Props {
  choice: Choice;
  onChange: (change: Partial<Choice>) => void;
}

/** What a thought can be given. All of it is optional. */
export function SortFields({ choice, onChange: set }: Props) {
  const { state, retry } = useLoad(readChoices);
  const choices = state.kind === "ready" ? state.value : null;

  return (
    <>
      <label className={LABEL}>
        Title (optional)
        <input
          className={CONTROL}
          maxLength={200}
          value={choice.title}
          onChange={(event) => {
            set({ title: event.target.value });
          }}
        />
      </label>
      <Choose
        label="Type"
        none="No type"
        options={choices?.types ?? []}
        value={choice.typeId}
        onPick={(typeId) => {
          set({ typeId });
        }}
      />
      <Choose
        label="Collection"
        none="None"
        options={choices?.collections ?? []}
        value={choice.collectionId}
        onPick={(collectionId) => {
          set({ collectionId });
        }}
      />
      {state.kind === "failed" && (
        <div role="alert" className="grid justify-items-start gap-1 text-sm">
          <p>Your types and collections did not load.</p>
          <button type="button" className="underline" onClick={retry}>
            Try again
          </button>
        </div>
      )}
      <label className={LABEL}>
        Labels
        <input
          className={CONTROL}
          placeholder="#water #cities"
          maxLength={500}
          value={choice.labels}
          onChange={(event) => {
            set({ labels: event.target.value });
          }}
        />
      </label>
    </>
  );
}
