/** Checks a new account before it is sent, so each box can say what is wrong. */
import type { NewAccountWritable } from "../../api/client";

export type Problems = Partial<Record<keyof NewAccountWritable, string>>;

// The same limits as server/sonder/accounts/schemas.py, which has the last word.
const NAME_MAX = 100;
const PASSWORD_MIN = 15;
const PASSWORD_MAX = 1024;
const EMAIL = /^[^@\s]+@[^@\s]+$/;

function nameProblem(name: string): string | undefined {
  const length = Array.from(name.trim()).length;
  if (length === 0) {
    return "Enter a name, or a nickname.";
  }
  return length > NAME_MAX
    ? `Use at most ${String(NAME_MAX)} characters.`
    : undefined;
}

function emailProblem(email: string): string | undefined {
  return EMAIL.test(email.trim())
    ? undefined
    : "Enter an email address, like you@example.com.";
}

function passwordProblem(password: string): string | undefined {
  // Counts characters as the server does, so an emoji is one.
  const length = Array.from(password).length;
  if (length < PASSWORD_MIN) {
    return `Use at least ${String(PASSWORD_MIN)} characters. This has ${String(length)}.`;
  }
  return length > PASSWORD_MAX
    ? `Use at most ${String(PASSWORD_MAX)} characters.`
    : undefined;
}

function invitationProblem(code: string): string | undefined {
  return code.trim() === "" ? "Paste your invitation code." : undefined;
}

export function findProblems(
  account: NewAccountWritable,
  invitationNeeded: boolean,
): Problems {
  const found = {
    invitation: invitationNeeded
      ? invitationProblem(account.invitation ?? "")
      : undefined,
    name: nameProblem(account.name),
    email: emailProblem(account.email),
    password: passwordProblem(account.password),
  };
  return Object.fromEntries(
    Object.entries(found).filter(([, problem]) => problem !== undefined),
  );
}
