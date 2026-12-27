import { useState } from "react";

import type { FieldDefinition, NoteType } from "../../api/client";
import { PrimaryButton } from "../../shared/PrimaryButton";
import { allTypes } from "../../shared/typeApi";
import { useLoad } from "../../shared/useLoad";
import { FieldDialog } from "./FieldDialog";
import { NameDialog } from "./NameDialog";
import { TypeSection } from "./TypeSection";
import { addField, createType, type Made } from "./typesApi";
import { Waiting } from "./Waiting";

/** Which form is open: a new type, or a new field of one type. */
type Form = { kind: "type" } | { kind: "field"; typeId: string } | null;

/** The types, and storing a new type or field among them. */
function useTypes() {
  const { state, retry, replace } = useLoad(allTypes);

  function keep(made: Made) {
    if ("problem" in made) {
      return made.problem;
    }
    if (state.kind === "ready") {
      const known = state.value.some(({ id }) => id === made.type.id);
      const swapped: NoteType[] = state.value.map((type) =>
        type.id === made.type.id ? made.type : type,
      );
      replace(known ? swapped : [...state.value, made.type]);
    }
    return "";
  }

  return {
    state,
    retry,
    create: async (name: string) => keep(await createType(name)),
    add: async (typeId: string, field: FieldDefinition) =>
      keep(await addField(typeId, field)),
  };
}

interface FormProps {
  form: Form;
  create: (name: string) => Promise<string>;
  add: (typeId: string, field: FieldDefinition) => Promise<string>;
  onClose: () => void;
}

function OpenForm({ form, create, add, onClose }: FormProps) {
  if (form === null) {
    return null;
  }
  if (form.kind === "field") {
    return (
      <FieldDialog
        onSave={(field) => add(form.typeId, field)}
        onClose={onClose}
      />
    );
  }
  return (
    <NameDialog
      title="New type"
      note="A type cannot be renamed or deleted yet."
      onSave={create}
      onClose={onClose}
    />
  );
}

export function TypesTab() {
  const { state, retry, create, add } = useTypes();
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
              onAddField={() => {
                setForm({ kind: "field", typeId: type.id });
              }}
            />
          ))}
        </>
      )}
      <OpenForm form={form} create={create} add={add} onClose={close} />
    </>
  );
}
