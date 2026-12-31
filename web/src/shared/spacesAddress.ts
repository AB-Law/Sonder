/**
 * The addresses of Spaces: the list at /#spaces, one space at /#spaces/<id>,
 * its timeline at /#spaces/<id>/timeline and its graph at /#spaces/<id>/graph.
 */
import { useSyncExternalStore } from "react";

import { onAddressChange } from "./noteAddress";

export const SPACES_ADDRESS = "#spaces";

function isSpaces(): boolean {
  return window.location.hash === SPACES_ADDRESS;
}

export function useSpacesRequested(): boolean {
  return useSyncExternalStore(onAddressChange, isSpaces);
}

const ONE_SPACE = /^#spaces\/([0-9a-f-]{36})$/;

export function spaceAddress(id: string): string {
  return `${SPACES_ADDRESS}/${id}`;
}

function currentSpace(): string | null {
  return ONE_SPACE.exec(window.location.hash)?.[1] ?? null;
}

/** The space the address names, or null anywhere else. */
export function useSpaceRequested(): string | null {
  return useSyncExternalStore(onAddressChange, currentSpace);
}

const TIMELINE = /^#spaces\/([0-9a-f-]{36})\/timeline$/;

export function timelineAddress(id: string): string {
  return `${spaceAddress(id)}/timeline`;
}

function currentTimeline(): string | null {
  return TIMELINE.exec(window.location.hash)?.[1] ?? null;
}

/** The space whose timeline the address names, or null anywhere else. */
export function useTimelineRequested(): string | null {
  return useSyncExternalStore(onAddressChange, currentTimeline);
}

const GRAPH = /^#spaces\/([0-9a-f-]{36})\/graph$/;

export function spaceGraphAddress(id: string): string {
  return `${spaceAddress(id)}/graph`;
}

function currentGraph(): string | null {
  return GRAPH.exec(window.location.hash)?.[1] ?? null;
}

/** The space whose graph the address names, or null anywhere else. */
export function useSpaceGraphRequested(): string | null {
  return useSyncExternalStore(onAddressChange, currentGraph);
}
