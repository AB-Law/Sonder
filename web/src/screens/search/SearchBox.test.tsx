import {
  act,
  cleanup,
  fireEvent,
  render,
  screen,
} from "@testing-library/react";
import { afterEach, expect, test } from "vitest";

import { showSearch } from "../../shared/searchAddress";
import { fakeApi } from "../../test/fakeApi";
import { SearchBox } from "./SearchBox";

const NOTE = "11111111-1111-4111-8111-111111111111";

function match(id: string, name: string) {
  return {
    note_id: id,
    name,
    paragraph_id: id,
    snippet: "Founded because of water.",
    type_name: null,
    spaces: [],
    edited_at: "2020-12-24T10:00:00Z",
    matched_by: "words",
  };
}

afterEach(() => {
  cleanup();
  window.history.replaceState(null, "", "/");
});

function open() {
  const notes = [match(NOTE, "Hidden rivers")];
  fakeApi({ "/search": { status: 200, body: { notes, meaning: "used" } } });
  render(<SearchBox />);
  act(() => {
    showSearch();
  });
  const box = screen.getByLabelText("Words to find");
  fireEvent.change(box, { target: { value: "water" } });
  return box;
}

test("an arrow goes to a result, which opens and closes the box", async () => {
  const box = open();
  const result = await screen.findByRole("link", { name: "Hidden rivers" });
  box.focus();

  fireEvent.keyDown(box, { key: "ArrowDown" });
  expect(document.activeElement).toBe(result);
  fireEvent.click(result);

  expect(window.location.pathname).toBe(`/notes/${NOTE}`);
  expect(screen.queryByRole("dialog")).toBeNull();
});

test("all results are on the search screen, with the same words", async () => {
  open();
  await screen.findByRole("link", { name: "Hidden rivers" });

  fireEvent.click(
    screen.getByRole("button", { name: "All results, with filters" }),
  );

  expect(window.location.hash).toBe("#search");
  expect(window.history.state).toMatchObject({ words: "water" });
  expect(screen.queryByRole("dialog")).toBeNull();
});
