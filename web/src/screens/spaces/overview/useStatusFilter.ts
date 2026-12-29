import { useState } from "react";

import type { Space } from "../../../api/client";
import type { Wanted } from "./StatusFilter";

/** Which status to list. Every note, while the space's labels are off. */
export function useStatusFilter(space: Space) {
  const [chosen, choose] = useState<Wanted>(null);
  const labels = space.switches.status === true;
  return { labels, wanted: labels ? chosen : null, choose };
}
