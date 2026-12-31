/**
 * Every tab of a browser shares one sign-in. So that an old tab cannot write as
 * whoever signed in since, each call names the account the tab shows, and the
 * server refuses it if the sign-in belongs to another.
 */
import { currentOwner } from "../shared/unsentStore";
import { client } from "./generated/client.gen";

// The same names as server/sonder/api/session.py.
const ACCOUNT_HEADER = "Sonder-Account";
const CHANGED_HEADER = "Sonder-Account-Changed";

export const tab = {
  /** Loads Sonder again, as whoever is signed in now. */
  openAgain: (): void => {
    window.location.assign("/");
  },
};

export function keepToOneAccount(): void {
  client.interceptors.request.use((request) => {
    const owner = currentOwner();
    if (owner !== null) {
      request.headers.set(ACCOUNT_HEADER, encodeURIComponent(owner));
    }
    return request;
  });
  client.interceptors.response.use((response) => {
    // What was not sent is already kept on this device, for its own account.
    if (response.headers.has(CHANGED_HEADER)) {
      tab.openAgain();
    }
    return response;
  });
}
