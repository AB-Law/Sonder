/** A note and what it links to: loading, failed, not stored or the map. */
import { useCallback } from "react";

import { PrimaryButton } from "../../../shared/PrimaryButton";
import { useLoad } from "../../../shared/useLoad";
import { readMap } from "./mapApi";
import { MapView } from "./MapView";
import "./map.css";

export function NoteMap({ noteId }: { noteId: string }) {
  const load = useCallback(() => readMap(noteId), [noteId]);
  const { state, retry, replace } = useLoad(load);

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
        replace({ ...data, links });
      }}
    />
  );
}
