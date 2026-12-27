/**
 * Saves still on their way from a text that has been left. A screen that reads
 * a text back waits for them, so it never shows one older than what was typed.
 */
const pending = new Set<Promise<void>>();

export function keepUntilSaved(save: Promise<void>): void {
  pending.add(save);
  void save.finally(() => pending.delete(save));
}

export async function savesDone(): Promise<void> {
  await Promise.all(pending);
}
