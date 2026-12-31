/** The calls for deleting the account. */
import {
  accountAbout,
  accountDelete,
  type DeletionNotice,
} from "../../api/client";

export type DeletionOutcome = "deleted" | "wrong" | "too-many" | "unanswered";

// 422 means what was typed cannot be a password.
const REFUSED = new Map<number | undefined, DeletionOutcome>([
  [403, "wrong"],
  [422, "wrong"],
  [429, "too-many"],
]);

/** How long backups keep a deleted account: no days on your own copy. */
export async function deletionNotice(): Promise<DeletionNotice | null> {
  const { data } = await accountAbout();
  return data ?? null;
}

export async function deleteAccount(
  password: string,
): Promise<DeletionOutcome> {
  const { response } = await accountDelete({ body: { password } });
  if (response?.ok) {
    return "deleted";
  }
  return REFUSED.get(response?.status) ?? "unanswered";
}
