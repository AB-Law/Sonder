/** The built-in templates, in the words of the choice. The server holds them. */
import type { NewSpace } from "../../api/client";

export type TemplateName = NewSpace["template"];

interface Template {
  name: string;
  holds: string;
  adds: string;
  /** Whether "Keep separate" starts on. */
  keepsSeparate: boolean;
}

export const TEMPLATES: Record<TemplateName, Template> = {
  story: {
    name: "Story",
    holds: "Characters, places, plotlines and themes",
    adds: "Adds the types Character, Place, Plotline and Theme.",
    keepsSeparate: true,
  },
  research: {
    name: "Research",
    holds: "Questions, sources and claims",
    adds: "Adds the types Question, Source and Claim.",
    keepsSeparate: false,
  },
  blank: {
    name: "Blank",
    holds: "Empty. Add what you need",
    adds: "Adds no types.",
    keepsSeparate: false,
  },
};

export const TEMPLATE_NAMES: TemplateName[] = ["story", "research", "blank"];
