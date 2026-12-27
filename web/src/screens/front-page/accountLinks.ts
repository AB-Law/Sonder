import { REGISTER_ADDRESS, SIGN_IN_ADDRESS } from "../../session/address";

export interface AccountLink {
  href: string;
  label: string;
}

interface AccountLinks {
  top: AccountLink;
  hero: AccountLink;
  last: AccountLink;
}

/** A copy holds one account: offer to create it only until it exists. */
export function accountLinks(hasAccount: boolean): AccountLinks {
  if (hasAccount) {
    const href = SIGN_IN_ADDRESS;
    return {
      top: { href, label: "Sign in" },
      hero: { href, label: "Open today’s page" },
      last: { href, label: "Sign in" },
    };
  }
  const href = REGISTER_ADDRESS;
  return {
    top: { href, label: "Create account" },
    hero: { href, label: "Start writing" },
    last: { href, label: "Create your account" },
  };
}
