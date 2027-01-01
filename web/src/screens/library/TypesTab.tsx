import { useState } from "react";

import type { FieldDefinition, NoteType } from "../../api/client";
import { PrimaryButton } from "../../shared/PrimaryButton";
import { allTypes } from "../../shared/typeApi";
import { useLoad } from "../../shared/useLoad";
import { OpenForm, type Changes, type Form } from "./TypeForms";
import { TypeSection } from "./TypeSection";
import {
  addField,
  createType,
  deleteType,
  renameType,
  type Made,
} from "./typesApi";
import { Waiting } from "./Waiting";

/** The types, and storing what is changed among them. */
function useTypes() {
  const { state, retry, replace } = useLoad(allTypes);
  const types = state.kind === "ready" ? state.value : [];

  function keep(made: Made) {
    if ("problem" in made) {
      return made.problem;
    }
    const known = types.some(({ id }) => id === made.type.id);
    const swapped: NoteType[] = types.map((type) =>
      type.id === made.type.id ? made.type : type,
    );
    replace(known ? swapped : [...types, made.type]);
    return "";
  }

  const changes: Changes = {
    create: async (name: string) => keep(await createType(name)),
    rename: async (typeId: string, name: string) =>
      keep(await renameType(typeId, name)),
    remove: async (typeId: string) => {
      const problem = await deleteType(typeId);
      if (!problem) {
        replace(types.filter(({ id }) => id !== typeId));
      }
      return problem;
    },
    add: async (typeId: string, field: FieldDefinition) =>
      keep(await addField(typeId, field)),
  };

  return { state, retry, changes };
}

export function TypesTab() {
  const { state, retry, changes } = useTypes();
  const [form, setForm] = useState<Form>(null);
  const close = () => {
    setForm(null);
  };

  return (
    <>
      <h1 className="font-display text-[44px] leading-none">Types</h1>
      <p className="text-quiet">
        A type gives a note its own fields. You make your own: none are built
        in.
      </p>
      {state.kind !== "ready" ? (
        <Waiting state={state.kind} what="your types" onRetry={retry} />
      ) : (
        <>
          <div className="justify-self-start">
            <PrimaryButton
              onClick={() => {
                setForm({ kind: "type" });
              }}
            >
              New type
            </PrimaryButton>
          </div>
          {state.value.length === 0 && (
            <p>
              No types yet. Notes work without one. Add a type when you want the
              same fields on many notes.
            </p>
          )}
          {state.value.map((type) => (
            <TypeSection
              key={type.id}
              type={type}
              onChange={(kind) => {
                setForm({ kind, type });
              }}
            />
          ))}
        </>
      )}
      <OpenForm form={form} onClose={close} {...changes} />
    </>
  );
}
