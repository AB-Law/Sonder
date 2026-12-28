/** What a block is headed. The templates' types read as lists of several. */
const SEVERAL: Partial<Record<string, string>> = {
  Character: "Characters",
  Place: "Places",
  Plotline: "Plotlines",
  Theme: "Themes",
  Question: "Questions",
  Source: "Sources",
  Claim: "Claims",
};

/** A type of the writer's own keeps its name, as its plural is not known. */
export function blockName(type: string): string {
  return SEVERAL[type] ?? type;
}
