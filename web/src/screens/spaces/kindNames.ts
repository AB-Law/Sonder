import { storableText } from "../../shared/storable";

/** The most kinds a new space takes. The server holds the same. */
export const MAX_KINDS = 20;

/** The names with the typed one added, unless it is empty or there already. */
export function withKind(names: string[], typed: string): string[] {
  const name = storableText(typed).trim();
  const known = names.some((each) => each.toLowerCase() === name.toLowerCase());
  return !name || known ? names : [...names, name];
}
