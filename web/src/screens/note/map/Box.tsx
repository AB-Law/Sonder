import type { KeyboardEvent, PointerEvent } from "react";

import type { Place } from "../../../api/client";
import { followPointer } from "./drag";
import { moved, type MapBox } from "./layout";

const STEP = 20;

const ARROWS: Partial<Record<string, readonly [number, number]>> = {
  ArrowLeft: [-STEP, 0],
  ArrowRight: [STEP, 0],
  ArrowUp: [0, -STEP],
  ArrowDown: [0, STEP],
};

/** `done` is false while the box is still being dragged. */
export type Move = (box: MapBox, to: Place, done: boolean) => void;

export const HELP_ID = "map-help";

export function at({ x, y }: Place) {
  return {
    left: `calc(50% + ${String(x)}px)`,
    top: `calc(50% + ${String(y)}px)`,
  };
}

export function Box({ box, onMove }: { box: MapBox; onMove: Move }) {
  function press(event: PointerEvent) {
    if (event.button !== 0) {
      return;
    }
    followPointer(event, (x, y, done) => {
      onMove(box, moved(box.place, x, y), done);
    });
  }

  function key(event: KeyboardEvent) {
    const step = ARROWS[event.key];
    if (step) {
      event.preventDefault();
      onMove(box, moved(box.place, ...step), true);
    }
  }

  return (
    <button
      type="button"
      data-box={box.id}
      className={box.center ? "map-box map-center" : "map-box"}
      style={at(box.place)}
      aria-describedby={HELP_ID}
      onPointerDown={press}
      onKeyDown={key}
    >
      {box.name}
    </button>
  );
}
