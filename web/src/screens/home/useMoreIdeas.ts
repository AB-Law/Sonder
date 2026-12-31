/** The unfinished ideas after the first few, read when they are asked for. */
import { useState } from "react";

import type { UnfinishedIdea, UnfinishedPage } from "../../api/client";
import { restOfUnfinished } from "./homeApi";

export function useMoreIdeas(first: UnfinishedPage) {
  const [rest, setRest] = useState<UnfinishedIdea[]>([]);
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);

  async function toggle() {
    if (busy) {
      return;
    }
    if (open) {
      setOpen(false);
      return;
    }
    setBusy(true);
    setFailed(false);
    const read = await restOfUnfinished(first.ideas.length);
    setBusy(false);
    if (read === null) {
      setFailed(true);
      return;
    }
    setRest(read);
    setOpen(true);
  }

  return { rest, open, busy, failed, toggle };
}
