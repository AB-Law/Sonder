/** The calls for a space's timeline. */
import {
  spacesNotes,
  spacesOne,
  timelineEvents,
  timelineRemove,
  timelineSave,
  type EventDetails,
  type Space,
  type SpaceNote,
  type TimelineEvent,
} from "../../../api/client";
import { savesDone } from "../../../shared/pendingSaves";

export interface Timeline {
  space: Space;
  events: TimelineEvent[];
  /** The space's notes, which are what an event can name. */
  notes: SpaceNote[];
}

/** "missing" when there is no such space, and null if it could not be read. */
export async function readTimeline(
  id: string,
): Promise<Timeline | "missing" | null> {
  await savesDone();
  const path = { space_id: id };
  const [space, events, notes] = await Promise.all([
    spacesOne({ path }),
    timelineEvents({ path }),
    spacesNotes({ path }),
  ]);
  if (space.response?.status === 404) {
    return "missing";
  }
  return space.data && events.data && notes.data
    ? { space: space.data, events: events.data, notes: notes.data }
    : null;
}

/** The server's own words for a refusal, or ours if it gave none. */
function refusal(error: unknown, otherwise: string): string {
  return typeof error === "object" &&
    error !== null &&
    "detail" in error &&
    typeof error.detail === "string"
    ? error.detail
    : otherwise;
}

/** Answers the timeline in its new order, or words saying why not. */
export async function saveEvent(
  spaceId: string,
  eventId: string,
  details: EventDetails,
): Promise<TimelineEvent[] | string> {
  const path = { space_id: spaceId, event_id: eventId };
  const sent = await timelineSave({ path, body: details });
  return sent.data ?? refusal(sent.error, "That was not saved. Try again.");
}

/** Answers what stopped it, or "" when the event is gone. */
export async function removeEvent(
  spaceId: string,
  eventId: string,
): Promise<string> {
  const path = { space_id: spaceId, event_id: eventId };
  const sent = await timelineRemove({ path });
  return sent.response?.ok
    ? ""
    : refusal(sent.error, "The event was not removed. Try again.");
}
