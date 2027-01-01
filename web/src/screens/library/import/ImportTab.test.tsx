import { cleanup, fireEvent, render, screen } from "@testing-library/react";
// jsdom's File cannot be sent in a test: Node's can.
import { File } from "node:buffer";
import { afterEach, expect, test } from "vitest";

import { fakeApi } from "../../../test/fakeApi";
import { ImportTab } from "./ImportTab";

afterEach(cleanup);

const REPORT = {
  file_name: "my-notes.zip",
  cloud_allowed: false,
  state: "done",
  total: 3,
  done: 3,
  notes_added: 1,
  journal_pages_added: 0,
  already_here: 0,
  not_imported: [],
  started_at: "2026-01-01T10:00:00Z",
};

function last(body: unknown) {
  return { "GET /import/folder": { status: 200, body } };
}

function choose(name: string) {
  fireEvent.change(screen.getByLabelText("File to import"), {
    target: { files: [new File(["zip"], name)] },
  });
}

function box(): HTMLInputElement {
  const found = screen.getByRole("checkbox", {
    name: "Let cloud AI read what I import",
  });
  if (!(found instanceof HTMLInputElement)) {
    throw new Error("The cloud box is not a checkbox");
  }
  return found;
}

test("a file of another kind is refused, and not sent", async () => {
  const sent = fakeApi(last(null));
  render(<ImportTab />);
  await screen.findByRole("button", { name: "Choose a file" });

  choose("holiday.rar");

  expect(screen.getByRole("alert").textContent).toBe(
    "holiday.rar was not imported. Choose a .zip or a .pdf file.",
  );
  expect(screen.queryByRole("button", { name: "Import" })).toBeNull();
  expect(sent).toHaveLength(1);
});

test("the cloud box starts unticked, and a tick goes with the file", async () => {
  const sent = fakeApi({
    ...last(null),
    "POST /import/folder": {
      status: 202,
      body: { ...REPORT, state: "running", done: 1, cloud_allowed: true },
    },
  });
  render(<ImportTab />);
  await screen.findByRole("button", { name: "Choose a file" });
  choose("my-notes.zip");
  expect(box().checked).toBe(false);

  fireEvent.click(box());
  fireEvent.click(screen.getByRole("button", { name: "Import" }));

  expect(await screen.findByText("Read 1 of 3 files")).toBeDefined();
  expect(sent.find(({ method }) => method === "POST")?.body).toBe("zip");
});

test("a refusal from the server is said, and the box is unticked again", async () => {
  fakeApi({ ...last(null), "POST /import/folder": { status: 422 } });
  render(<ImportTab />);
  await screen.findByRole("button", { name: "Choose a file" });
  choose("empty.zip");
  fireEvent.click(box());

  fireEvent.click(screen.getByRole("button", { name: "Import" }));

  expect((await screen.findByRole("alert")).textContent).toBe(
    "empty.zip was not imported. There is no Markdown file in this zip.",
  );
  expect(box().checked).toBe(false);
});

test("problems are named, with a way to what was left", async () => {
  fakeApi(
    last({
      ...REPORT,
      not_imported: [
        { path: "notes/harbour.md", reason: "damaged" },
        { path: "notes/minister.md", reason: "changed", note_id: "n1" },
        {
          path: "journal/2026-03-04.md",
          reason: "day_has_page",
          day: "2026-03-04",
        },
      ],
    }),
  );
  render(<ImportTab />);

  await screen.findByRole("heading", { name: "Imported, with problems" });
  expect(screen.getByText("notes/harbour.md")).toBeDefined();
  expect(
    screen.getByRole("link", { name: "Open your note" }).getAttribute("href"),
  ).toBe("/notes/n1");
  expect(
    screen.getByRole("link", { name: "Open that day" }).getAttribute("href"),
  ).toBe("/today/2026-03-04");
});

test("the same file again says nothing is new", async () => {
  fakeApi(last({ ...REPORT, notes_added: 0, already_here: 3 }));
  render(<ImportTab />);

  await screen.findByRole("heading", { name: "Nothing new to import" });
  fireEvent.click(screen.getByRole("button", { name: "Import another file" }));

  expect(screen.getByRole("button", { name: "Choose a file" })).toBeDefined();
});

test("an import that stopped can be tried again", async () => {
  fakeApi(last({ ...REPORT, state: "failed" }));
  render(<ImportTab />);
  await screen.findByRole("heading", { name: "The import stopped" });

  fireEvent.click(screen.getByRole("button", { name: "Try again" }));

  expect(screen.getByRole("button", { name: "Choose a file" })).toBeDefined();
});

test("when the last import cannot be read, it says so", async () => {
  fakeApi({ "/import/folder": "down" });
  render(<ImportTab />);

  expect((await screen.findByRole("alert")).textContent).toContain(
    "your last import did not open",
  );
});

test("what came in without a link or picture is listed", async () => {
  fakeApi(
    last({
      ...REPORT,
      missing: [
        {
          path: "notes/walk.md",
          note_id: "11111111-1111-4111-8111-111111111111",
          kind: "link",
          what: "old-map.md",
          name: "A walk by the canal",
        },
      ],
      missing_total: 1,
    }),
  );
  render(<ImportTab />);

  await screen.findByRole("heading", { name: "Imported, with problems" });
  const heading = "Imported, but something is missing (1)";
  expect(screen.getByRole("heading", { name: heading })).toBeDefined();
  const note = screen.getByRole("link", { name: "A walk by the canal" });
  expect(note.getAttribute("href")).toContain("11111111");
  const why = "The link to “old-map.md” found no file. It stays as words.";
  expect(screen.getByText(why)).toBeDefined();
});

const PDF_REPORT = {
  ...REPORT,
  file_name: "river-study.pdf",
  total: 1,
  done: 1,
  pdf: {
    note_id: "11111111-1111-4111-8111-111111111111",
    file_id: "22222222-2222-4222-8222-222222222222",
    pages: 12,
    pages_with_text: 12,
    name: "river-study",
  },
};

test("a PDF is sent, and shows its note and a way to the file", async () => {
  const sent = fakeApi({
    ...last(null),
    "POST /import/pdf": { status: 201, body: PDF_REPORT },
  });
  render(<ImportTab />);
  await screen.findByRole("button", { name: "Choose a file" });
  choose("river-study.pdf");

  fireEvent.click(screen.getByRole("button", { name: "Import" }));

  await screen.findByRole("heading", { name: "Imported" });
  expect(screen.getByText("The text of 12 pages")).toBeDefined();
  expect(screen.getByRole("link", { name: "river-study" })).toBeDefined();
  expect(
    screen.getByRole("link", { name: "Open the PDF" }).getAttribute("href"),
  ).toBe("/api/files/22222222-2222-4222-8222-222222222222");
  expect(sent.filter(({ method }) => method === "POST")).toHaveLength(1);
});

test("a scanned PDF says why nothing was imported", async () => {
  const why = "This PDF has no text in it.";
  fakeApi({
    ...last(null),
    "POST /import/pdf": { status: 422, body: { detail: why } },
  });
  render(<ImportTab />);
  await screen.findByRole("button", { name: "Choose a file" });
  choose("old-letter.pdf");

  fireEvent.click(screen.getByRole("button", { name: "Import" }));

  await screen.findByRole("heading", { name: "Nothing was imported" });
  expect(screen.getByText("old-letter.pdf")).toBeDefined();
  expect(screen.getByText(why)).toBeDefined();
  fireEvent.click(screen.getByRole("button", { name: "Choose another file" }));
  expect(screen.getByRole("button", { name: "Choose a file" })).toBeDefined();
});
