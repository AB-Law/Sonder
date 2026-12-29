/** What the event form holds, and what it means to the server. */
import type { EventDetails, Side, TimelineEvent } from "../../../api/client";
import { storableText } from "../../../shared/storable";
import { readDate, writtenDate } from "./eventDates";

export interface Draft {
  name: string;
  kind: "date" | "place";
  date: string;
  side: Side;
  anchorId: string;
  words: string;
  noteId: string;
}

function placeOf(event: TimelineEvent | null, others: TimelineEvent[]) {
  const fallback = { side: "after", anchor_id: "", words: "" } as const;
  const first = { ...fallback, anchor_id: others[0]?.id ?? "" };
  const { side, anchor_id, words } = event?.placement ?? first;
  return { side, anchorId: anchor_id, words: words ?? "" };
}

/** When an event happens, as the form shows it. */
function timeOf(event: TimelineEvent | null, others: TimelineEvent[]) {
  // With nothing to place it by, a new event starts with a date.
  const dated = event ? Boolean(event.date) : others.length === 0;
  return {
    kind: dated ? ("date" as const) : ("place" as const),
    date: event?.date ? writtenDate(event.date) : "",
    ...placeOf(event, others),
  };
}

/** The form for an event, or an empty one. `others` can place it. */
export function draftOf(
  event: TimelineEvent | null,
  others: TimelineEvent[],
): Draft {
  return {
    name: event?.name ?? "",
    noteId: event?.note?.id ?? "",
    ...timeOf(event, others),
  };
}

/** Whether going from this event to the ones it is placed by meets `id`. */
function leadsTo(events: TimelineEvent[], from: string, id: string): boolean {
  const seen = new Set<string>();
  let current: string | undefined = from;
  while (current !== undefined && !seen.has(current)) {
    if (current === id) {
      return true;
    }
    seen.add(current);
    const at: string = current;
    current = events.find((each) => each.id === at)?.placement?.anchor_id;
  }
  return false;
}

function circle(events: TimelineEvent[], id: string, anchorId: string) {
  if (!leadsTo(events, anchorId, id)) {
    return null;
  }
  const name = (of: string) => events.find((each) => each.id === of)?.name;
  return `That makes a circle: “${name(anchorId) ?? ""}” is already placed by way of “${name(id) ?? ""}”.`;
}

function when(
  draft: Draft,
  id: string,
  events: TimelineEvent[],
): Pick<EventDetails, "date" | "placement"> | string {
  if (draft.kind === "date") {
    const date = readDate(draft.date);
    return date === null
      ? "Write a date like 14 October 1912, October 1912 or 1912. Or place it by another event."
      : { date };
  }
  if (!draft.anchorId) {
    return "Choose an event to place it by.";
  }
  const words = storableText(draft.words).trim();
  const placement = {
    side: draft.side,
    anchor_id: draft.anchorId,
    words: words || null,
  };
  return circle(events, id, draft.anchorId) ?? { placement };
}

/** What to send for the form, or words saying what is wrong with it. */
export function detailsOf(
  draft: Draft,
  id: string,
  events: TimelineEvent[],
): EventDetails | string {
  const name = storableText(draft.name).trim();
  if (!name) {
    return "Give it a name first.";
  }
  const time = when(draft, id, events);
  return typeof time === "string"
    ? time
    : { name, note_id: draft.noteId || null, ...time };
}
