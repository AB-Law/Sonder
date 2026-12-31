/** The note's status in each space that has labels on. */
import { useCallback, useEffect, useState } from "react";

import {
  announceStatusChosen,
  labelledStatuses,
  saveStatus,
  type LabelledStatus,
  type NoteStatus,
} from "../../shared/noteStatus";
import { onSpacesChanged } from "../../shared/spacesChanged";
import { useLoad } from "../../shared/useLoad";

export function useNoteStatuses(noteId: string) {
  const [version, setVersion] = useState(0);
  useEffect(
    () =>
      onSpacesChanged(() => {
        setVersion((count) => count + 1);
      }),
    [],
  );
  // A new version reads again.
  const load = useCallback(
    () => labelledStatuses(noteId),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [noteId, version],
  );
  const { state, retry, replace } = useLoad(load);
  const [failed, setFailed] = useState(false);

  async function choose(
    shown: LabelledStatus[],
    spaceId: string,
    status: NoteStatus,
  ) {
    setFailed(false);
    if (await saveStatus(spaceId, noteId, status)) {
      replace(
        shown.map((each) =>
          each.space_id === spaceId ? { ...each, status } : each,
        ),
      );
      announceStatusChosen();
    } else {
      setFailed(true);
    }
  }

  return { state, retry, failed, choose };
}
