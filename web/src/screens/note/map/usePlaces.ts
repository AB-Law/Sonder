/** Where the boxes are: as saved, then as moved on this screen. */
import { useState } from "react";

import type { BoxPosition, Place } from "../../../api/client";
import type { Move } from "./Box";
import { placeBox } from "./mapApi";
import { PositionSaver } from "./positionSaver";
import { NOT_SAVED, SAVED } from "./useLinks";

export function usePlaces(
  noteId: string,
  saved: BoxPosition[],
  say: (words: string) => void,
) {
  const [places, setPlaces] = useState<ReadonlyMap<string, Place>>(
    () =>
      new Map(saved.map(({ note_id, x, y }) => [note_id, { x, y }] as const)),
  );
  const [saver] = useState(
    () =>
      new PositionSaver(
        (boxId, place) => placeBox(noteId, boxId, place),
        (stored) => {
          say(stored ? SAVED : NOT_SAVED);
        },
      ),
  );

  const move: Move = (box, to, done) => {
    setPlaces((before) => new Map(before).set(box.id, to));
    if (done && !box.removed) {
      saver.save(box.id, to);
    }
  };

  return { places, move };
}
