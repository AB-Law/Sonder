/** The Home page calls, with each reply turned into what the screen cares about. */
import {
  homeMoreUnfinished,
  homeReadHome,
  inboxWaiting,
  type HomePage,
  type UnfinishedIdea,
  type WaitingThought,
} from "../../api/client";
import { savesDone } from "../../shared/pendingSaves";

/**
 * The last page read, so that it can still be shown without a connection. Kept
 * in memory only: it holds journal writing.
 */
let remembered: { email: string; page: HomePage } | null = null;

/** Null when it could not be read. */
export async function readHome(email: string): Promise<HomePage | null> {
  // What was just typed should be on the page.
  await savesDone();
  const { data } = await homeReadHome();
  if (data) {
    remembered = { email, page: data };
    return data;
  }
  return !navigator.onLine && remembered?.email === email
    ? remembered.page
    : null;
}

/** The ideas after the first `shown`. Null when they could not all be read. */
export async function restOfUnfinished(
  shown: number,
): Promise<UnfinishedIdea[] | null> {
  const rest: UnfinishedIdea[] = [];
  let more = true;
  while (more) {
    const { data } = await homeMoreUnfinished({
      query: { skip: shown + rest.length },
    });
    if (!data) {
      return null;
    }
    rest.push(...data.ideas);
    more = data.more && data.ideas.length > 0;
  }
  return rest;
}

/** What is in the Inbox, newest first. Null when it could not be read. */
export async function readWaiting(): Promise<WaitingThought[] | null> {
  await savesDone();
  return (await inboxWaiting()).data ?? null;
}
