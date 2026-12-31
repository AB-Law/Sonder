/** A note and its links both ways: loading, failed, not stored or the map. */
import { useCallback, useEffect, useRef, useState } from "react";

import { useLinksChanged } from "../../../shared/linksChanged";
import { PrimaryButton } from "../../../shared/PrimaryButton";
import { useLoad } from "../../../shared/useLoad";
import { readMap, type Read } from "./mapApi";
import { MapView } from "./MapView";
import "./map.css";

/**
 * Reads the map again when `revision` grows, keeping what is on the screen
 * until the answer is in.
 */
function useReread(
  revision: number,
  load: () => Promise<Read | null>,
  replace: (value: Read) => void,
) {
  const first = useRef(revision);
  /** Grows with each change made on the map, which an older read lacks. */
  const changes = useRef(0);

  useEffect(() => {
    if (revision === first.current) {
      return;
    }
    let wanted = true;
    const read = async () => {
      const before = changes.current;
      const value = await load();
      if (!wanted || value === null) {
        return;
      }
      if (changes.current !== before) {
        await read();
        return;
      }
      replace(value);
    };
    void read();
    return () => {
      wanted = false;
    };
  }, [revision, load, replace]);

  return () => {
    changes.current += 1;
  };
}

export function NoteMap({
  noteId,
  revision = 0,
}: {
  noteId: string;
  revision?: number;
}) {
  const load = useCallback(() => readMap(noteId), [noteId]);
  const { state, retry, replace } = useLoad(load);
  // Also after a change made in the Details panel.
  const [panelChanges, setPanelChanges] = useState(0);
  const linksChanged = useCallback(() => {
    setPanelChanges((count) => count + 1);
  }, []);
  useLinksChanged("map", linksChanged);
  const changed = useReread(revision + panelChanges, load, replace);

  if (state.kind === "loading") {
    return (
      <p role="status" className="map-empty">
        Loading the map…
      </p>
    );
  }
  if (state.kind === "failed") {
    return (
      <div role="alert" className="grid justify-items-start gap-3 px-5 py-4">
        <p>The map did not open. Sonder is not answering.</p>
        <PrimaryButton onClick={retry}>Try again</PrimaryButton>
      </div>
    );
  }
  const data = state.value;
  if (data === "missing") {
    return <p className="map-empty">Write something first, then map it.</p>;
  }
  return (
    <MapView
      key={noteId}
      noteId={noteId}
      data={data}
      onLinks={(links) => {
        changed();
        replace({ ...data, links });
      }}
    />
  );
}
