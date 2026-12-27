import { useId, type InputHTMLAttributes, type ReactNode } from "react";

export interface FieldProps {
  label: string;
  name: string;
  value: string;
  onChange: (value: string) => void;
  autoComplete: string;
  type?: InputHTMLAttributes<HTMLInputElement>["type"];
  help?: string;
  /** What is wrong with the value. It takes the place of the help. */
  problem?: string | undefined;
  /** A button inside the right edge of the box. */
  trailing?: ReactNode;
}

export function Field(props: FieldProps) {
  const id = useId();
  const noteId = `${id}-note`;
  const note = props.problem ?? props.help;

  return (
    <div className="grid gap-1.5">
      <label htmlFor={id} className="text-sm font-semibold">
        {props.label}
      </label>
      <div className="relative">
        <input
          id={id}
          name={props.name}
          type={props.type ?? "text"}
          autoComplete={props.autoComplete}
          value={props.value}
          onChange={(event) => {
            props.onChange(event.target.value);
          }}
          required
          aria-invalid={props.problem !== undefined}
          aria-describedby={note === undefined ? undefined : noteId}
          className={`min-h-12 w-full rounded-[10px] border border-control bg-panel px-3.5 aria-invalid:border-danger ${props.trailing ? "pr-19" : ""}`}
        />
        {props.trailing}
      </div>
      {note !== undefined && (
        <p
          id={noteId}
          className={`text-sm ${props.problem ? "font-medium text-danger" : "text-quiet"}`}
        >
          {note}
        </p>
      )}
    </div>
  );
}
