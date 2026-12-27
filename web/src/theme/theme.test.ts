// @vitest-environment node
import { readFileSync } from "node:fs";
import { expect, test } from "vitest";

const css = readFileSync(new URL("theme.css", import.meta.url), "utf8");
const COLOUR =
  /--color-([a-z-]+): light-dark\((#[0-9a-f]{6}), (#[0-9a-f]{6})\);/g;

/** How bright a colour looks, as defined by the WCAG accessibility standard. */
function luminance(hex: string): number {
  const [red = 0, green = 0, blue = 0] = [1, 3, 5].map((start) => {
    const channel = parseInt(hex.slice(start, start + 2), 16) / 255;
    return channel <= 0.04045
      ? channel / 12.92
      : ((channel + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * red + 0.7152 * green + 0.0722 * blue;
}

function contrast(first: string, second: string): number {
  const [low = 0, high = 0] = [luminance(first), luminance(second)].sort(
    (a, b) => a - b,
  );
  return (high + 0.05) / (low + 0.05);
}

function palette(theme: "light" | "dark"): Map<string, string> {
  const colours = new Map<string, string>();
  for (const [, name = "", light = "", dark = ""] of css.matchAll(COLOUR)) {
    colours.set(name, theme === "light" ? light : dark);
  }
  return colours;
}

const TEXT = ["ink", "quiet", "accent", "danger"];
const SURFACES = ["page", "panel", "selected"];

test.each(["light", "dark"] as const)(
  "text is readable on every surface in the %s theme",
  (theme) => {
    const colours = palette(theme);

    for (const text of TEXT) {
      for (const surface of SURFACES) {
        const ratio = contrast(
          colours.get(text) ?? "",
          colours.get(surface) ?? "",
        );
        // 4.5 is the WCAG 2.2 AA minimum for normal text.
        expect(ratio, `${text} on ${surface}`).toBeGreaterThanOrEqual(4.5);
      }
    }
  },
);

// Text on the gold button needs 4.5, and the edge of an input needs 3.
test.each([
  ["on-accent", "accent", 4.5],
  ["on-accent", "accent-hover", 4.5],
  ["ink", "highlight", 4.5],
  ["control", "page", 3],
  ["control", "panel", 3],
])("%s stands out enough on %s in both themes", (front, back, minimum) => {
  for (const theme of ["light", "dark"] as const) {
    const colours = palette(theme);
    const ratio = contrast(colours.get(front) ?? "", colours.get(back) ?? "");

    expect(ratio, theme).toBeGreaterThanOrEqual(minimum);
  }
});
