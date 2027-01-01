/** What a space made from a built-in template is called. */
import type { NewSpace } from "../../api/client";

type TemplateName = NewSpace["template"];

/** A space set up by hand has no such name. */
export const TEMPLATE_NAMES: Record<TemplateName, string> = {
  story: "Story",
  research: "Research",
  blank: "",
};
