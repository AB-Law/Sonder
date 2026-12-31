/**
 * The front page and the account forms have addresses of their own, so the
 * browser's Back button moves between them.
 */
import { useSyncExternalStore } from "react";

import { onAddressChange } from "../shared/noteAddress";

export const REGISTER_ADDRESS = "#register";
export const SIGN_IN_ADDRESS = "#sign-in";
export const FORGOTTEN_PASSWORD_ADDRESS = "#forgotten-password";
export const FRONT_PAGE_ADDRESS = "#";
export const PREFERENCES_ADDRESS = "#preferences";
export const PRIVACY_ADDRESS = "#privacy";
export const HOME_ADDRESS = "#";
// An invitation link is this, then the code. What follows "#" is not sent to
// the server with the page, so the code is in no server log.
const INVITATION_ADDRESS = "#invitation=";

function subscribe(onChange: () => void): () => void {
  window.addEventListener("hashchange", onChange);
  return () => {
    window.removeEventListener("hashchange", onChange);
  };
}

function asksForAccount(): boolean {
  const { hash } = window.location;
  return (
    hash === REGISTER_ADDRESS ||
    hash === SIGN_IN_ADDRESS ||
    hash === FORGOTTEN_PASSWORD_ADDRESS ||
    hash.startsWith(INVITATION_ADDRESS)
  );
}

function asksToJoin(): boolean {
  const { hash } = window.location;
  return hash === REGISTER_ADDRESS || hash.startsWith(INVITATION_ADDRESS);
}

/** True when the visitor asked to create an account. */
export function useJoinRequested(): boolean {
  return useSyncExternalStore(subscribe, asksToJoin);
}

/** The code of the invitation link that was opened, or nothing. */
export function invitationInAddress(): string {
  const { hash } = window.location;
  return hash.startsWith(INVITATION_ADDRESS)
    ? hash.slice(INVITATION_ADDRESS.length)
    : "";
}

/** True when the visitor asked for a form rather than the front page. */
export function useAccountRequested(): boolean {
  return useSyncExternalStore(subscribe, asksForAccount);
}

function asksForPreferences(): boolean {
  return window.location.hash === PREFERENCES_ADDRESS;
}

/** True when someone signed in asked for their preferences. */
export function usePreferencesRequested(): boolean {
  // The menu changes the address without a "hashchange".
  return useSyncExternalStore(onAddressChange, asksForPreferences);
}

function asksForPrivacy(): boolean {
  return window.location.hash === PRIVACY_ADDRESS;
}

/** True on the privacy page, which anyone may read, signed in or not. */
export function usePrivacyRequested(): boolean {
  return useSyncExternalStore(subscribe, asksForPrivacy);
}

function asksForPasswordHelp(): boolean {
  return window.location.hash === FORGOTTEN_PASSWORD_ADDRESS;
}

/** True when someone at the sign-in form has forgotten their password. */
export function usePasswordHelpRequested(): boolean {
  return useSyncExternalStore(subscribe, asksForPasswordHelp);
}

export function goToSignIn(): void {
  window.location.hash = SIGN_IN_ADDRESS;
}

/** Drops the form's address once someone is in, without a step in history. */
export function clearAddress(): void {
  const { pathname, search } = window.location;
  window.history.replaceState(null, "", `${pathname}${search}`);
}
