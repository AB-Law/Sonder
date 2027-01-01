import type { FieldDefinition, NoteType } from "../../api/client";
import { FormDialog } from "../../shared/FormDialog";
import { FieldDialog } from "./FieldDialog";
import { NameDialog } from "./NameDialog";

/** Which form is open: a new type, or a change to one type. */
export type Form =
  | { kind: "type" }
  | { kind: "field" | "rename" | "delete"; type: NoteType }
  | null;

/** Each answers what is wrong, or "" when it was stored. */
export interface Changes {
  create: (name: string) => Promise<string>;
  rename: (typeId: string, name: string) => Promise<string>;
  remove: (typeId: string) => Promise<string>;
  add: (typeId: string, field: FieldDefinition) => Promise<string>;
}

interface Props extends Changes {
  form: Form;
  onClose: () => void;
}

export function OpenForm({ form, onClose, ...changes }: Props) {
  if (form === null) {
    return null;
  }
  if (form.kind === "type") {
    return (
      <NameDialog
        title="New type"
        note="You can rename or delete it later."
        onSave={changes.create}
        onClose={onClose}
      />
    );
  }
  const { id, name } = form.type;
  if (form.kind === "field") {
    return (
      <FieldDialog
        onSave={(field) => changes.add(id, field)}
        onClose={onClose}
      />
    );
  }
  if (form.kind === "rename") {
    return (
      <NameDialog
        title="Rename type"
        note="Its notes and fields stay as they are."
        now={name}
        action="Rename"
        onSave={(next) => changes.rename(id, next)}
        onClose={onClose}
      />
    );
  }
  return (
    <FormDialog
      title={`Delete the type ${name}?`}
      action="Delete type"
      warning
      onSave={() => changes.remove(id)}
      onClose={onClose}
    >
      <p>
        Its notes are kept, with their words, as plain notes. What they hold in
        its fields is deleted for good.
      </p>
    </FormDialog>
  );
}
