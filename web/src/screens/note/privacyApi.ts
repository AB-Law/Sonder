/** The calls for who may read one note. */
import {
  privacyChoose,
  privacyRead,
  type PrivacyDetail,
  type PrivacySetting,
} from "../../api/client";
import { savesDone } from "../../shared/pendingSaves";
import { allLinksSettled } from "./linkSync";

export async function readPrivacy(
  noteId: string,
): Promise<PrivacyDetail | null> {
  // What was just typed may hold a link that keeps a paragraph back.
  await savesDone();
  await allLinksSettled();
  const { data } = await privacyRead({ path: { note_id: noteId } });
  return data ?? null;
}

export async function choosePrivacy(
  noteId: string,
  setting: PrivacySetting,
): Promise<PrivacyDetail | null> {
  const { data } = await privacyChoose({
    path: { note_id: noteId },
    body: { setting },
  });
  return data ?? null;
}
