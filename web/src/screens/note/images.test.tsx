import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, test } from "vitest";

import { fakeApi } from "../../test/fakeApi";
import { canShow } from "./extensions";
import { NoteScreen } from "./NoteScreen";
import { pastedFiles } from "./pictureInput";

const NOTE = "11111111-1111-4111-8111-111111111111";
const IMAGE = "44444444-4444-4444-8444-444444444444";

afterEach(cleanup);

async function open(extra: object[] = []) {
  const paragraph = {
    type: "paragraph",
    attrs: { id: "22222222-2222-4222-8222-222222222222" },
    content: [{ type: "text", text: "Covered." }],
  };
  const content = { type: "doc", content: [paragraph, ...extra] };
  const sent = fakeApi({
    [`/notes/${NOTE}`]: {
      status: 200,
      body: { version: { id: NOTE, content }, paragraphs: [] },
    },
  });
  render(<NoteScreen address={{ id: NOTE, fresh: false }} />);
  await screen.findByRole("textbox", { name: "Note text" });
  return sent;
}

function pick(file: File): void {
  fireEvent.change(screen.getByLabelText("Picture to add"), {
    target: { files: [file] },
  });
}

test("a stored picture shows with its description", async () => {
  await open([
    { type: "noteImage", attrs: { imageId: IMAGE, alt: "The weir" } },
  ]);

  const picture = await screen.findByRole("img", { name: "The weir" });
  expect(picture.getAttribute("src")).toBe(`/api/images/${IMAGE}`);
  expect(screen.getByLabelText("Picture description")).toHaveProperty(
    "value",
    "The weir",
  );
});

test("a file that is not a picture is refused and not sent", async () => {
  const sent = await open();

  pick(new File(["words"], "a.txt", { type: "text/plain" }));

  const problem = await screen.findByText(/was not added/);
  expect(problem.getAttribute("role")).toBe("alert");
  expect(sent.filter(({ path }) => path.includes("image"))).toEqual([]);
});

test("a picture the app cannot take is not put in the note", async () => {
  await open();

  pick(new File(["x"], "a.png", { type: "image/png" }));

  const problem = await screen.findByText(/Check that Sonder is running/);
  expect(problem.getAttribute("role")).toBe("alert");
  expect(screen.queryByRole("img")).toBeNull();
});

function clipboard(types: Record<string, string>) {
  const file = new File(["x"], "a.png", { type: "image/png" });
  const data = { getData: (type: string) => types[type] ?? "", files: [file] };
  return Object.assign(new Event("paste"), data);
}

test.each([
  ["a copied picture", { "text/html": "<img src='x'>" }, 1],
  ["copied words", { "text/html": "<p>a</p>", "text/plain": "a" }, 0],
])("%s is told apart when pasting", (_name, types, files) => {
  // jsdom has no DataTransfer, so only the two parts that are read stand in.
  const data: unknown = clipboard(types);
  expect(pastedFiles(isTransfer(data) ? data : null)).toHaveLength(files);
});

function isTransfer(value: unknown): value is DataTransfer {
  return typeof value === "object" && value !== null && "getData" in value;
}

test("a picture from elsewhere cannot be opened as one of ours", () => {
  const content = {
    type: "doc",
    content: [{ type: "image", attrs: { src: "https://example.com/a.png" } }],
  };

  expect(canShow(content)).toBe(false);
});
