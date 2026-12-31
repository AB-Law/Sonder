/** The calls for your views on the topic that a note is. */
import {
  viewsRejectView,
  viewsTakeBackView,
  viewsViewsOnNote,
  type DatedView,
} from "../../api/client";
import { savesDone } from "../../shared/pendingSaves";

export async function readTopicViews(
  noteId: string,
): Promise<readonly DatedView[] | null> {
  // Words just removed must not still be listed.
  await savesDone();
  const { data } = await viewsViewsOnNote({ path: { note_id: noteId } });
  return data ?? null;
}

/** "Not my view". */
export async function rejectView(viewId: string): Promise<boolean> {
  const { response } = await viewsRejectView({ path: { view_id: viewId } });
  return response?.ok ?? false;
}

export async function takeBackView(viewId: string): Promise<boolean> {
  const { response } = await viewsTakeBackView({ path: { view_id: viewId } });
  return response?.ok ?? false;
}
