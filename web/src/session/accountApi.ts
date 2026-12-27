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

export type Opening =
  SignedIn | Unreachable | { kind: "register" } | { kind: "sign-in" };

export type RegisterOutcome =
  SignedIn | Unreachable | { kind: "closed" } | { kind: "invalid" };

export type SignInOutcome = SignedIn | Unreachable | { kind: "wrong" };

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
  return { kind: data.open ? "register" : "sign-in" };
}

export async function register(
  body: NewAccountWritable,
): Promise<RegisterOutcome> {
  const { data, response } = await accountsRegister({ body });
  if (data) {
    return { kind: "signed-in", account: data };
  }
  if (response?.status === 409) {
    return { kind: "closed" };
  }
  return response?.status === 422 ? { kind: "invalid" } : UNREACHABLE;
}

export async function signIn(
  body: CredentialsWritable,
): Promise<SignInOutcome> {
  const { data, response } = await accountsSignIn({ body });
  if (data) {
    return { kind: "signed-in", account: data };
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
