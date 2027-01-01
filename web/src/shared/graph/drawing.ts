/**
 * The lines, the zoom and the panning, drawn with Cytoscape.js. Dots and words
 * are buttons laid over it (GraphBoard.tsx), moved along with its viewport.
 */
import cytoscape, { type Core, type ElementDefinition } from "cytoscape";

import { isAi, isCount, isMention, type Graph, type GraphLink } from "./model";
import type { Place } from "./places";

const ZOOM_STEP = 1.3;
/** Names and words that are hidden when far out show from here in. */
const CLOSE_ENOUGH = 0.9;
/** Further out than this, names cannot be read and would only cover dots. */
const FAR = 0.5;
const PADDING = 60;

export interface Colours {
  yours: string;
  ai: string;
}

function classesOf(link: GraphLink): string {
  if (isCount(link)) {
    return isAi(link) ? "counted by-ai" : "counted";
  }
  if (isMention(link)) {
    return "by-ai mention";
  }
  return isAi(link) ? "by-ai" : "";
}

function elements(
  graph: Graph,
  places: Map<string, Place>,
): ElementDefinition[] {
  return [
    ...graph.notes.map((note) => ({
      data: { id: note.id },
      classes: note.group ? "group" : "",
      position: { ...(places.get(note.id) ?? { x: 0, y: 0 }) },
    })),
    ...graph.links.map((link) => ({
      data: { id: link.id, source: link.from, target: link.to },
      classes: classesOf(link),
    })),
  ];
}

function styles(colours: Colours): cytoscape.StylesheetStyle[] {
  return [
    // The dot itself is the button above; this only says where lines stop.
    {
      selector: "node",
      style: { width: 40, height: 40, "background-opacity": 0 },
    },
    { selector: "node.group", style: { width: 66, height: 66 } },
    {
      selector: "edge",
      style: {
        width: 1.5,
        "curve-style": "bezier",
        "line-color": colours.yours,
        "target-arrow-shape": "triangle",
        "target-arrow-color": colours.yours,
      },
    },
    {
      selector: "edge.by-ai",
      style: {
        "line-style": "dashed",
        "line-dash-pattern": [5, 5],
        "line-color": colours.ai,
        "target-arrow-color": colours.ai,
      },
    },
    // A count of links, and a mention, point neither way.
    {
      selector: "edge.counted, edge.mention",
      style: { "target-arrow-shape": "none" },
    },
  ];
}

export interface Drawing {
  zoomIn: () => void;
  zoomOut: () => void;
  fit: () => void;
  /** Brings a dot into view if it is outside it. */
  show: (noteId: string) => void;
  paint: (colours: Colours) => void;
  destroy: () => void;
}

interface Surface {
  canvas: HTMLElement;
  /** Holds the buttons, in the drawing's own measure. */
  layer: HTMLElement;
  onLink: (linkId: string) => void;
}

type Middle = (edge: cytoscape.EdgeSingular) => Place;

/** Without a canvas there are no curves to measure, so the ends are halved. */
function between(edge: cytoscape.EdgeSingular): Place {
  const from = edge.source().position();
  const to = edge.target().position();
  return { x: (from.x + to.x) / 2, y: (from.y + to.y) / 2 };
}

/** Puts each link's words on the middle of its line. */
function placeWords(cy: Core, layer: HTMLElement, middle: Middle) {
  for (const words of layer.querySelectorAll<HTMLElement>("[data-link]")) {
    const edge = cy.getElementById(words.dataset.link ?? "");
    if (edge.isEdge()) {
      const { x, y } = middle(edge);
      words.style.left = `${String(x)}px`;
      words.style.top = `${String(y)}px`;
    }
  }
}

function follow(cy: Core, layer: HTMLElement) {
  const move = () => {
    const { x, y } = cy.pan();
    layer.style.transform = `translate(${String(x)}px, ${String(y)}px) scale(${String(cy.zoom())})`;
    layer.dataset.close = String(cy.zoom() >= CLOSE_ENOUGH);
    layer.dataset.far = String(cy.zoom() < FAR);
    // Words stay their own size when the drawing is shrunk.
    layer.style.setProperty("--unscale", String(Math.max(1, 1 / cy.zoom())));
  };
  cy.on("viewport", move);
  move();
}

function create(
  canvas: HTMLElement,
  headless: boolean,
  options: cytoscape.CytoscapeOptions,
): Core {
  return cytoscape({
    ...options,
    ...(headless ? { headless, styleEnabled: true } : { container: canvas }),
    layout: { name: "preset", fit: false },
    minZoom: 0.05,
    maxZoom: 2,
    autoungrabify: true,
    boxSelectionEnabled: false,
    autounselectify: true,
  });
}

/** Fits all the dots, without blowing a few of them up to fill the screen. */
function fitAll(cy: Core) {
  cy.fit(cy.nodes(), PADDING);
  if (cy.zoom() > 1) {
    cy.zoom(1);
    cy.center(cy.nodes());
  }
}

function controls(cy: Core, headless: boolean) {
  const zoomBy = (factor: number) => {
    const renderedPosition = { x: cy.width() / 2, y: cy.height() / 2 };
    cy.zoom({ level: cy.zoom() * factor, renderedPosition });
  };
  return {
    zoomIn: () => {
      zoomBy(ZOOM_STEP);
    },
    zoomOut: () => {
      zoomBy(1 / ZOOM_STEP);
    },
    fit: () => {
      fitAll(cy);
    },
    show: (noteId: string) => {
      const node = cy.getElementById(noteId);
      if (node.empty() || headless) {
        return;
      }
      const { x, y } = node.renderedPosition();
      if (x < 0 || y < 0 || x > cy.width() || y > cy.height()) {
        cy.center(node);
      }
    },
  };
}

/** Fits again whenever the drawing's room changes, as when the panel opens. */
function keepFitted(cy: Core, canvas: HTMLElement): () => void {
  const observer = new ResizeObserver(() => {
    cy.resize();
    fitAll(cy);
  });
  observer.observe(canvas);
  return () => {
    observer.disconnect();
  };
}

export function draw(
  surface: Surface,
  graph: Graph,
  places: Map<string, Place>,
  colours: Colours,
): Drawing {
  const { canvas, layer, onLink } = surface;
  // A test's page has no canvas to draw on.
  const headless = !("ResizeObserver" in window);
  const cy = create(canvas, headless, {
    elements: elements(graph, places),
    style: styles(colours),
  });
  follow(cy, layer);
  cy.on("tap", "edge", (event: cytoscape.EventObjectEdge) => {
    onLink(event.target.id());
  });
  fitAll(cy);
  cy.ready(() => {
    placeWords(cy, layer, headless ? between : (edge) => edge.midpoint());
  });
  const stopFitting = headless ? null : keepFitted(cy, canvas);
  return {
    ...controls(cy, headless),
    paint: (next) => {
      cy.style(styles(next));
    },
    destroy: () => {
      stopFitting?.();
      cy.destroy();
    },
  };
}
