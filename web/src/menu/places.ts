/**
 * The places the menu lists. Only screens that exist are here; a new one is one
 * more entry. The addresses start at "/", so they work from a note or a day.
 */
export type PlaceId =
  | "home"
  | "today"
  | "inbox"
  | "library"
  | "spaces"
  | "explore"
  | "review"
  | "search"
  | "assistant"
  | "settings";

export interface Place {
  id: PlaceId;
  name: string;
  address: string;
  /** The keys that also go there, as shown and as told to screen readers. */
  keys?: { shown: string; told: string };
}

export const HOME: Place = { id: "home", name: "Home", address: "/" };
export const TODAY: Place = { id: "today", name: "Today", address: "/today" };
export const INBOX: Place = { id: "inbox", name: "Inbox", address: "/#inbox" };
export const LIBRARY: Place = {
  id: "library",
  name: "Library",
  address: "/#library",
};
export const SPACES: Place = {
  id: "spaces",
  name: "Spaces",
  address: "/#spaces",
};
export const EXPLORE: Place = {
  id: "explore",
  name: "Explore",
  address: "/#explore",
};
export const REVIEW: Place = {
  id: "review",
  name: "Review",
  address: "/#review",
};
export const SEARCH: Place = {
  id: "search",
  name: "Search",
  address: "/#search",
  keys: { shown: "Ctrl K", told: "Control+K Meta+K" },
};
export const ASSISTANT: Place = {
  id: "assistant",
  name: "Assistant",
  address: "/#assistant",
};
export const SETTINGS: Place = {
  id: "settings",
  name: "Settings",
  address: "/#preferences",
};

function libraryOrHome(path: string, hash: string): PlaceId | null {
  if (/^#library($|[/?])/.test(hash)) {
    return "library";
  }
  return path === "/" && hash === "" ? "home" : null;
}

/** The place an address belongs to, or null on a note. */
export function placeOf(path: string, hash: string): PlaceId | null {
  // The same order as the screens are picked in, in Member.tsx.
  if (/^#preferences($|\/)/.test(hash)) {
    return "settings";
  }
  const whole = [SEARCH, INBOX, REVIEW, ASSISTANT].find(
    ({ address }) => address === `/${hash}`,
  );
  if (whole) {
    return whole.id;
  }
  const section = /^#(spaces|explore)($|\/)/.exec(hash)?.[1];
  if (section === "spaces" || section === "explore") {
    return section;
  }
  if (path === "/today" || path.startsWith("/today/")) {
    return "today";
  }
  return libraryOrHome(path, hash);
}
