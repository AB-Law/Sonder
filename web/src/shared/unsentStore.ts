/**
 * What has been written but has not reached the server, kept in the browser's
 * storage so that closing the browser loses nothing. It is written at once, on
 * the thread that types, and removed once the server has the text. Each entry
 * names the account that wrote it, and only that account sends it.
 */
import type { Version } from "../api/client";
import { forgetThoughtsOf } from "./unsentThoughts";

export type Content = Version["content"];

/** One save, kept unchanged until it is answered, so a resend is recognised. */
export interface SaveRequest {
  noteId: string;
  versionId: string;
  /** Null for a note that is not stored yet. */
  basedOnId: string | null;
  content: Content;
}

export interface Unsent {
  noteId: string;
  /** The last version the server is known to have. */
  baseId: string | null;
  /** Sent, or about to be, and not yet answered. */
  request: SaveRequest | null;
  /** Written after `request`, and not yet sent. */
  content: Content | null;
  words: boolean;
  /** Another text was stored, and the writer has not been told yet. */
  conflict: boolean;
  /** When this was written, in milliseconds. */
  at: number;
}

const PREFIX = "sonder:unsent:";

/** The account signed in on this page. */
let owner: string | null = null;

export function setOwner(next: string | null): void {
  owner = next;
}

export function currentOwner(): string | null {
  return owner;
}

function prefixOf(account: string | null): string {
  return `${PREFIX}${encodeURIComponent(account ?? "")}:`;
}

export function newKey(account: string | null): string {
  return `${prefixOf(account)}${crypto.randomUUID()}`;
}

/** False if the browser would not keep it, such as when its storage is full. */
export function writeUnsent(key: string, unsent: Unsent): boolean {
  try {
    window.localStorage.setItem(key, JSON.stringify(unsent));
    return true;
  } catch {
    return false;
  }
}

export function removeUnsent(key: string): void {
  window.localStorage.removeItem(key);
}

function isObject(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function isId(value: unknown): value is string | null {
  return value === null || typeof value === "string";
}

function isRequest(value: unknown): value is SaveRequest {
  return (
    isObject(value) &&
    typeof value.noteId === "string" &&
    typeof value.versionId === "string" &&
    isId(value.basedOnId) &&
    isObject(value.content)
  );
}

function isText(value: Record<string, unknown>): boolean {
  return (
    typeof value.noteId === "string" &&
    isId(value.baseId) &&
    (value.request === null || isRequest(value.request)) &&
    (value.content === null || isObject(value.content))
  );
}

function isUnsent(value: unknown): value is Unsent {
  return (
    isObject(value) &&
    isText(value) &&
    typeof value.words === "boolean" &&
    typeof value.conflict === "boolean" &&
    typeof value.at === "number"
  );
}

/** An entry that cannot be read is left where it is, never removed. */
function read(key: string): Unsent | null {
  try {
    const value: unknown = JSON.parse(window.localStorage.getItem(key) ?? "");
    return isUnsent(value) ? value : null;
  } catch {
    return null;
  }
}

/** Everything one account has waiting, oldest first. */
export function unsentOf(account: string | null): [string, Unsent][] {
  const prefix = prefixOf(account);
  return Object.keys(window.localStorage)
    .filter((key) => key.startsWith(prefix))
    .flatMap((key): [string, Unsent][] => {
      const unsent = read(key);
      return unsent ? [[key, unsent]] : [];
    })
    .sort(([, a], [, b]) => a.at - b.at);
}

/** For an account that was deleted: nothing of it stays in this browser. */
export function forgetUnsentOf(account: string | null): void {
  const prefix = prefixOf(account);
  Object.keys(window.localStorage)
    .filter((key) => key.startsWith(prefix))
    .forEach(removeUnsent);
  forgetThoughtsOf(account);
}
