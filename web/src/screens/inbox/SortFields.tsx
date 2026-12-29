import { useRef } from "react";

import { CONTROL } from "../../shared/controlStyles";
import { allGroups, type Group } from "../../shared/groupApi";
import { allSpaces, spaceChoiceName, type Space } from "../../shared/spaceApi";
import { allTypes } from "../../shared/typeApi";
import { SpaceSuggestion } from "../../shared/SpaceSuggestion";
import { useLoad } from "../../shared/useLoad";
import type { Choice } from "./inboxApi";

const LABEL = "grid gap-1.5 text-sm font-semibold";

async function readChoices() {
  const [types, collections, spaces] = await Promise.all([
    allTypes(),
    allGroups("collections"),
    allSpaces(),
  ]);
  return types && collections && spaces ? { types, collections, spaces } : null;
}

type Choices = NonNullable<Awaited<ReturnType<typeof readChoices>>>;

/** What can be picked until the lists are read. */
const NONE_YET: Choices = { types: [], collections: [], spaces: [] };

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

interface SpaceProps {
  noteId: string;
  spaces: Space[];
  value: string;
  onPick: (id: string) => void;
}

/** The space, and what a separate one means for the thought. */
function SpaceChoice({ noteId, spaces, value, onPick }: SpaceProps) {
  const space = spaces.find((each) => each.id === value);
  const list = useRef<HTMLDivElement>(null);
  const focusList = () => list.current?.querySelector("select")?.focus();
  return (
    <div ref={list} className="grid gap-1.5">
      <Choose
        label="Space"
        none="None"
        options={spaces.map((each) => ({
          id: each.id,
          name: spaceChoiceName(each),
        }))}
        value={value}
        onPick={onPick}
      />
      {space?.kept_separate && (
        <p className="text-sm text-quiet">
          It will belong only to {space.name}.
        </p>
      )}
      {!space && spaces.length > 0 && (
        <div className="text-sm">
          <SpaceSuggestion
            noteId={noteId}
            buttonClass="underline"
            onAccept={(id) => {
              focusList();
              onPick(id);
            }}
            onGone={focusList}
          />
        </div>
      )}
    </div>
  );
}

function NotLoaded({ onRetry }: { onRetry: () => void }) {
  return (
    <div role="alert" className="grid justify-items-start gap-1 text-sm">
      <p>Your spaces, types and collections did not load.</p>
      <button type="button" className="underline" onClick={onRetry}>
        Try again
      </button>
    </div>
  );
}

interface Props {
  noteId: string;
  choice: Choice;
  onChange: (change: Partial<Choice>) => void;
}

/** What a thought can be given. All of it is optional. */
export function SortFields({ noteId, choice, onChange: set }: Props) {
  const { state, retry } = useLoad(readChoices);
  const choices = state.kind === "ready" ? state.value : NONE_YET;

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
      <SpaceChoice
        noteId={noteId}
        spaces={choices.spaces}
        value={choice.spaceId}
        onPick={(spaceId) => {
          set({ spaceId });
        }}
      />
      <Choose
        label="Type"
        none="No type"
        options={choices.types}
        value={choice.typeId}
        onPick={(typeId) => {
          set({ typeId });
        }}
      />
      <Choose
        label="Collection"
        none="None"
        options={choices.collections}
        value={choice.collectionId}
        onPick={(collectionId) => {
          set({ collectionId });
        }}
      />
      {state.kind === "failed" && <NotLoaded onRetry={retry} />}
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
