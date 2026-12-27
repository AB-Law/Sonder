import { useState } from "react";

import { Field, type FieldProps } from "./Field";

type Props = Omit<FieldProps, "type" | "trailing" | "label" | "name">;

/** A password box with a button that shows what was typed. */
export function PasswordField(props: Props) {
  const [visible, setVisible] = useState(false);

  return (
    <Field
      {...props}
      label="Password"
      name="password"
      type={visible ? "text" : "password"}
      trailing={
        <button
          type="button"
          aria-label={visible ? "Hide password" : "Show password"}
          onClick={() => {
            setVisible(!visible);
          }}
          className="absolute top-0.5 right-0.5 min-h-11 min-w-16 cursor-pointer rounded-lg text-sm font-semibold text-accent"
        >
          {visible ? "Hide" : "Show"}
        </button>
      }
    />
  );
}
