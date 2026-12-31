/** The account calls, with each reply turned into what the screens care about. */
import {
  accountsCurrent,
  accountsRegister,
  accountsRegistration,
  accountsSignIn,
  accountsSignOut,
  type Account,
  type CredentialsWritable,
  type NewAccountWritable,
} from "../api/client";

export interface SignedIn {
  kind: "signed-in";
  account: Account;
}

/** No answer, or an answer that means the app or its database is not working. */
interface Unreachable {
  kind: "unreachable";
}

interface Visiting {
  kind: "register" | "sign-in";
  /** A hosted server, where every sign-up needs an invitation. */
  invitationNeeded: boolean;
}

export type Opening = SignedIn | Unreachable | Visiting;

export type RegisterOutcome =
  | SignedIn
  | Unreachable
  | { kind: "closed" }
  | { kind: "invalid" }
  | { kind: "not-invited" }
  | { kind: "too-many" };

export type SignInOutcome =
  SignedIn | Unreachable | { kind: "wrong" } | { kind: "too-many" };

const UNREACHABLE: Unreachable = { kind: "unreachable" };

/** Which screen to open with: signed in already, or register, or sign in. */
export async function openSession(): Promise<Opening> {
  const current = await accountsCurrent();
  if (current.data) {
    return { kind: "signed-in", account: current.data };
  }
  if (current.response?.status !== 401) {
    return UNREACHABLE;
  }
  const { data } = await accountsRegistration();
  if (!data) {
    return UNREACHABLE;
  }
  return {
    kind: data.open ? "register" : "sign-in",
    invitationNeeded: data.invitation_needed,
  };
}

/** False too when the app did not answer. */
export async function isInvitationNeeded(): Promise<boolean> {
  const { data } = await accountsRegistration();
  return data?.invitation_needed === true;
}

// What the server's refusals of a new account mean.
const REFUSED = {
  403: "not-invited",
  409: "closed",
  422: "invalid",
  429: "too-many",
} as const;

function isRefusal(status: number | undefined): status is keyof typeof REFUSED {
  return status !== undefined && status in REFUSED;
}

export async function register(
  body: NewAccountWritable,
): Promise<RegisterOutcome> {
  const { data, response } = await accountsRegister({ body });
  if (data) {
    return { kind: "signed-in", account: data };
  }
  const status = response?.status;
  return isRefusal(status) ? { kind: REFUSED[status] } : UNREACHABLE;
}

export async function signIn(
  body: CredentialsWritable,
): Promise<SignInOutcome> {
  const { data, response } = await accountsSignIn({ body });
  if (data) {
    return { kind: "signed-in", account: data };
  }
  if (response?.status === 429) {
    return { kind: "too-many" };
  }
  // 422 means what was typed cannot be an account's email or password.
  const refused = response?.status === 401 || response?.status === 422;
  return refused ? { kind: "wrong" } : UNREACHABLE;
}

/** Says whether the sign-in was really ended. */
export async function signOut(): Promise<boolean> {
  const { response } = await accountsSignOut();
  return response?.ok === true;
}
