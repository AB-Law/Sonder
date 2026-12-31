/** Lines stop at the edge of a box, so that their arrows can be seen. */
import { useEffect, useState, type RefObject } from "react";

import type { Place } from "../../../api/client";

export interface Size {
  width: number;
  height: number;
}

const UNMEASURED: Size = { width: 0, height: 0 };
const GAP = 4;

/** The point on the way from `end` to `other` where the box at `end` stops. */
export function edge(end: Place, other: Place, size = UNMEASURED): Place {
  const x = other.x - end.x;
  const y = other.y - end.y;
  const part = Math.min(
    (size.width / 2 + GAP) / Math.abs(x),
    (size.height / 2 + GAP) / Math.abs(y),
  );
  // Boxes on top of each other leave no room to stop short.
  return part < 0.5 ? { x: end.x + x * part, y: end.y + y * part } : end;
}

/** How big each box on the board is, by its note's ID. `ids` names them all. */
export function useBoxSizes(board: RefObject<HTMLElement | null>, ids: string) {
  const [sizes, setSizes] = useState<ReadonlyMap<string, Size>>(new Map());

  useEffect(() => {
    // A test's page has no layout, and no observer to tell of one.
    if (!("ResizeObserver" in window)) {
      return;
    }
    const boxes = [
      ...(board.current?.querySelectorAll<HTMLElement>("[data-box]") ?? []),
    ];
    // It also reports once for each box as soon as it starts watching.
    const observer = new ResizeObserver(() => {
      setSizes(
        new Map(
          boxes.map((box) => [
            box.dataset.box ?? "",
            { width: box.offsetWidth, height: box.offsetHeight },
          ]),
        ),
      );
    });
    boxes.forEach((box) => {
      observer.observe(box);
    });
    return () => {
      observer.disconnect();
    };
  }, [board, ids]);

  return sizes;
}
