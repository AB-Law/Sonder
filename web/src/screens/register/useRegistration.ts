import { useState, type SyntheticEvent } from "react";

import type { Account, NewAccountWritable } from "../../api/client";
import {
  register,
  type RegisterOutcome,
  type SignedIn,
} from "../../session/accountApi";
import { invitationInAddress } from "../../session/address";
import { findProblems, type Problems } from "./problems";

type Status =
  "editing" | "creating" | "taken" | Exclude<RegisterOutcome, SignedIn>["kind"];

function focusFirst(form: HTMLFormElement, problems: Problems): void {
  const [first] = Object.keys(problems);
  const box = first === undefined ? null : form.elements.namedItem(first);
  if (box instanceof HTMLInputElement) {
    box.focus();
  }
}

/** The state of the register form and what happens when it is sent. */
export function useRegistration(
  onSignedIn: (account: Account) => void,
  invitationNeeded: boolean,
) {
  const [values, setValues] = useState<NewAccountWritable>(() => ({
    name: "",
    email: "",
    password: "",
    invitation: invitationInAddress(),
  }));
  const [problems, setProblems] = useState<Problems>({});
  const [status, setStatus] = useState<Status>("editing");

  function finish(outcome: RegisterOutcome) {
    if (outcome.kind === "signed-in") {
      onSignedIn(outcome.account);
    } else if (outcome.kind === "closed" && invitationNeeded) {
      // A hosted server is never full: the refusal is about the email.
      setStatus("taken");
    } else {
      setStatus(outcome.kind);
    }
  }

  function submit(event: SyntheticEvent<HTMLFormElement>) {
    event.preventDefault();
    if (status === "creating") {
      return;
    }
    const found = findProblems(values, invitationNeeded);
    setProblems(found);
    if (Object.keys(found).length > 0) {
      setStatus("editing");
      focusFirst(event.currentTarget, found);
      return;
    }
    setStatus("creating");
    const { invitation, ...account } = values;
    const sent = invitationNeeded
      ? { ...account, invitation: invitation ?? null }
      : account;
    void register(sent).then(finish);
  }

  function change(field: keyof NewAccountWritable) {
    return (value: string) => {
      setValues((before) => ({ ...before, [field]: value }));
    };
  }

  return { values, problems, status, submit, change, invitationNeeded };
}
