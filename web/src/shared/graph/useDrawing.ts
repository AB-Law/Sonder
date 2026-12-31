/** Keeps a drawing for the graph on screen, and its colours to the theme. */
import { useEffect, useRef, useState, type RefObject } from "react";

import { draw, type Colours, type Drawing } from "./drawing";
import type { Graph, OnPick } from "./model";
import type { Place } from "./places";

interface Marks {
  yours: RefObject<HTMLSpanElement | null>;
  ai: RefObject<HTMLSpanElement | null>;
}

/** The canvas cannot read a theme's colour, so two hidden marks are read. */
function coloursOf({ yours, ai }: Marks): Colours {
  const read = (mark: HTMLElement | null) =>
    (mark && getComputedStyle(mark).color) ?? "gray";
  return { yours: read(yours.current), ai: read(ai.current) };
}

function onThemeChange(repaint: () => void): () => void {
  const observer = new MutationObserver(repaint);
  observer.observe(document.documentElement, {
    attributeFilter: ["data-theme"],
  });
  const system = window.matchMedia("(prefers-color-scheme: dark)");
  system.addEventListener("change", repaint);
  return () => {
    observer.disconnect();
    system.removeEventListener("change", repaint);
  };
}

export function useDrawing(
  graph: Graph,
  places: Map<string, Place>,
  onPick: OnPick,
) {
  const canvas = useRef<HTMLDivElement>(null);
  const layer = useRef<HTMLDivElement>(null);
  const yours = useRef<HTMLSpanElement>(null);
  const ai = useRef<HTMLSpanElement>(null);
  const drawing = useRef<Drawing | null>(null);
  const pick = useRef(onPick);
  useEffect(() => {
    pick.current = onPick;
  }, [onPick]);

  useEffect(() => {
    if (!canvas.current || !layer.current) {
      return;
    }
    const onLink = (id: string) => {
      pick.current({ kind: "link", id }, null);
    };
    const made = draw(
      { canvas: canvas.current, layer: layer.current, onLink },
      graph,
      places,
      coloursOf({ yours, ai }),
    );
    drawing.current = made;
    const stop = onThemeChange(() => {
      made.paint(coloursOf({ yours, ai }));
    });
    return () => {
      stop();
      made.destroy();
      drawing.current = null;
    };
  }, [graph, places]);

  // One object for good, so that it can be handed on while rendering.
  const [controls] = useState(() => ({
    zoomIn: () => drawing.current?.zoomIn(),
    zoomOut: () => drawing.current?.zoomOut(),
    fit: () => drawing.current?.fit(),
    show: (noteId: string) => drawing.current?.show(noteId),
  }));

  return { canvas, layer, yours, ai, controls };
}
