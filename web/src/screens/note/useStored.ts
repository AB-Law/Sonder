import { useState } from "react";

import type { SaveStatus } from "./noteSaver";

/**
 * Whether the note exists on the server, which labels and a type need. Once
 * true it stays so, while later text is being saved.
 */
export function useStored(versionId: string | null, status: SaveStatus) {
  const [stored, setStored] = useState(versionId !== null);
  if (!stored && status === "saved") {
    setStored(true);
  }
  return stored;
}
