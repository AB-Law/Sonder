import { Field } from "../../shared/account/Field";
import { PasswordField } from "../../shared/account/PasswordField";
import { Notice } from "../../shared/Notice";
import { PrimaryButton } from "../../shared/PrimaryButton";
import type { useRegistration } from "./useRegistration";

interface Props {
  registration: ReturnType<typeof useRegistration>;
}

const NOTICES: Partial<Record<Props["registration"]["status"], string>> = {
  "not-invited":
    "That invitation cannot be used. It may be used up or expired. Ask for a new one.",
  "too-many": "Too many wrong tries. Wait 15 minutes, then try again.",
  taken: "That email already has an account. Sign in instead.",
  invalid: "The account was not created. Check each box, then try again.",
  unreachable:
    "Sonder is not answering, so the account was not created. Check that it is running, then try again.",
};

export function RegisterForm({ registration }: Props) {
  const { values, problems, status, submit, change } = registration;
  const creating = status === "creating";
  const notice = NOTICES[status];

  return (
    <>
      {notice !== undefined && <Notice>{notice}</Notice>}
      <form noValidate onSubmit={submit} className="grid gap-4.5">
        {registration.invitationNeeded && (
          <Field
            label="Invitation code"
            name="invitation"
            autoComplete="off"
            value={values.invitation ?? ""}
            onChange={change("invitation")}
            problem={problems.invitation}
          />
        )}
        <Field
          label="Name"
          name="name"
          autoComplete="name"
          value={values.name}
          onChange={change("name")}
          problem={problems.name}
        />
        <Field
          label="Email"
          name="email"
          type="email"
          autoComplete="username"
          value={values.email}
          onChange={change("email")}
          help="You sign in with this. Sonder sends no email."
          problem={problems.email}
        />
        <PasswordField
          autoComplete="new-password"
          value={values.password}
          onChange={change("password")}
          help="At least 15 characters. A short sentence works well. There is no reset email, so keep it somewhere safe."
          problem={problems.password}
        />
        <PrimaryButton busy={creating}>
          {creating ? "Creating your account…" : "Create account"}
        </PrimaryButton>
      </form>
    </>
  );
}
