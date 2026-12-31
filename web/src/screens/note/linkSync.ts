/**
 * Keeps the stored links in step with the links in the text: one for each note
 * the text links to. Links made elsewhere, with no paragraph, are left alone,
 * and so are links that AI made: the text never held them.
 */
import {
  linksCreate,
  linksOutgoing,
  linksRemove,
  type OutgoingLink,
} from "../../api/client";
import { keepUntilSaved } from "../../shared/pendingSaves";
import { mentionsIn, type Mentions } from "./linkMentions";
import { learnNames } from "./linkNames";
import type { Content } from "./noteApi";

/** What was last brought into step, so that other saves ask nothing. */
const synced = new Map<string, string>();
const queues = new Map<string, Promise<void>>();

async function makeLink(
  noteId: string,
  target: string,
  passage: string,
  kind?: OutgoingLink["link"]["kind"],
): Promise<boolean> {
  const { data, response } = await linksCreate({
    body: {
      link_id: crypto.randomUUID(),
      from_note_id: noteId,
      to_note_id: target,
      passage_id: passage,
      ...(kind && { kind }),
    },
  });
  // The note it points at was deleted: the text keeps its words, marked so.
  if (response?.status === 404) {
    learnNames([[target, null]]);
    return true;
  }
  return data !== undefined;
}

/** Removes a text link that is no longer true, and says what it was. */
async function dropStale(links: OutgoingLink[], mentions: Mentions) {
  const kept = new Set<string>();
  const kinds = new Map<string, OutgoingLink["link"]["kind"]>();
  let done = true;
  for (const { link } of links) {
    // Removing one would reject it for good.
    if (link.origin === "ai") {
      continue;
    }
    const { to_note_id: target, passage_id: passage } = link;
    const paragraphs = mentions.get(target);
    if (passage === null || paragraphs?.includes(passage)) {
      kept.add(target);
      continue;
    }
    // Moved to another paragraph: it is made again, saying the same.
    kinds.set(target, link.kind);
    const { response } = await linksRemove({ path: { link_id: link.id } });
    done &&= response?.ok === true;
  }
  return { kept, kinds, done };
}

async function sync(noteId: string, mentions: Mentions): Promise<boolean> {
  const { data } = await linksOutgoing({ path: { note_id: noteId } });
  if (!data) {
    return false;
  }
  learnNames(data.map((one) => [one.link.to_note_id, one.target_name]));
  const stale = await dropStale(data, mentions);
  let { done } = stale;
  for (const [target, [passage]] of mentions) {
    if (passage && !stale.kept.has(target) && target !== noteId) {
      const kind = stale.kinds.get(target);
      done = (await makeLink(noteId, target, passage, kind)) && done;
    }
  }
  return done;
}

/** Call with text the server has stored. A failure is tried at the next call. */
export function syncLinks(noteId: string, content: Content): Promise<void> {
  const mentions = mentionsIn(content);
  const wanted = JSON.stringify([...mentions]);
  const run = async () => {
    if (synced.get(noteId) === wanted) {
      return;
    }
    if (await sync(noteId, mentions)) {
      synced.set(noteId, wanted);
    } else {
      synced.delete(noteId);
    }
  };
  // One at a time, so that two saves cannot both make the same link.
  const next = (queues.get(noteId) ?? Promise.resolve()).then(run, run);
  queues.set(noteId, next);
  // A screen outside this one waits for the links as it does for the text.
  keepUntilSaved(next);
  return next;
}

/** Resolves once the links being brought into step have been. */
export function linksSettled(noteId: string): Promise<void> {
  return queues.get(noteId) ?? Promise.resolve();
}

/** The same, for every note. */
export async function allLinksSettled(): Promise<void> {
  await Promise.allSettled(queues.values());
}

/** On opening a note: reads the current names, and repairs a missed link. */
export function openLinks(noteId: string, content: Content): void {
  if (mentionsIn(content).size > 0) {
    synced.delete(noteId);
    void syncLinks(noteId, content);
  }
}
