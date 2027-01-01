import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { setOwner } from "../../shared/unsentStore";
import { thoughtsOf } from "../../shared/unsentThoughts";
import { fakeApi } from "../../test/fakeApi";
import { Capture } from "./Capture";

/** The box with a plain button to open it, as the menu has. */
function Captured() {
  return (
    <Capture>
      {(control) => (
        <button type="button" onClick={control.open}>
          Capture
        </button>
      )}
    </Capture>
  );
}

afterEach(() => {
  cleanup();
  window.localStorage.clear();
});

const STORED = { status: 201, body: { id: "stored" } };

function box() {
  return screen.getByRole("textbox", { name: "Your thought" });
}

function openBox() {
  fireEvent.click(screen.getByRole("button", { name: "Capture" }));
}

function write(words: string) {
  fireEvent.change(box(), { target: { value: words } });
}

function pressSave() {
  fireEvent.click(screen.getByRole("button", { name: "Save" }));
}

test("a thought is saved with no title or type", async () => {
  const sent = fakeApi({ "POST /inbox": STORED });
  render(<Captured />);
  openBox();
  write("A river\n\nunder the road");
  fireEvent.keyDown(box(), { key: "Enter", ctrlKey: true });

  await screen.findByText("Saved to the Inbox");

  // The box closes just after the message appears.
  await vi.waitFor(() => {
    expect(screen.queryByRole("dialog")).toBeNull();
  });
  expect(sent[0]?.body).toContain('"text":"under the road"');
  openBox();
  expect(box()).toHaveProperty("value", "");
});

test("an empty box sends nothing", () => {
  const sent = fakeApi({});
  render(<Captured />);
  openBox();
  write("  \n ");
  pressSave();

  expect(screen.getByRole("alert").textContent).toBe("Write something first.");
  expect(sent).toHaveLength(0);
});

test("while saving, it says so and sends once", async () => {
  const sent = fakeApi({ "POST /inbox": "never" });
  render(<Captured />);
  openBox();
  write("slow");
  pressSave();
  fireEvent.keyDown(box(), { key: "Enter", ctrlKey: true });

  expect(screen.getByRole("button", { name: "Saving…" })).toBeDefined();
  expect(box()).toHaveProperty("readOnly", true);
  await vi.waitFor(() => {
    expect(sent).toHaveLength(1);
  });
});

test("a failed save keeps the words and resends the same note", async () => {
  const answers: Parameters<typeof fakeApi>[0] = {
    "POST /inbox": { status: 500 },
  };
  const sent = fakeApi(answers);
  render(<Captured />);
  openBox();
  write("keep me");
  pressSave();
  expect((await screen.findByRole("alert")).textContent).toContain("Not saved");

  fireEvent.click(screen.getByRole("button", { name: "Cancel" }));
  openBox();
  expect(box()).toHaveProperty("value", "keep me");
  answers["POST /inbox"] = STORED;
  pressSave();

  await screen.findByText("Saved to the Inbox");
  expect(sent[1]?.body).toBe(sent[0]?.body);
});

test("a save that fails after the box is closed is still said", async () => {
  fakeApi({ "POST /inbox": { status: 500 } });
  render(<Captured />);
  openBox();
  write("words");
  pressSave();
  fireEvent.click(screen.getByRole("button", { name: "Cancel" }));

  await screen.findByText("Not saved. Your words are still in Capture.");
});

test("an ended sign-in is said plainly", async () => {
  fakeApi({ "POST /inbox": { status: 401 } });
  render(<Captured />);
  openBox();
  write("words");
  pressSave();

  expect((await screen.findByRole("alert")).textContent).toContain("sign in");
});

test("C opens it, except while typing", () => {
  render(
    <>
      <input aria-label="Somewhere else" />
      <Captured />
    </>,
  );
  const input = screen.getByRole("textbox", { name: "Somewhere else" });
  fireEvent.keyDown(input, { key: "c" });
  fireEvent.keyDown(document.body, { key: "c", ctrlKey: true });
  expect(screen.queryByRole("dialog")).toBeNull();

  fireEvent.keyDown(document.body, { key: "c" });

  expect(screen.getByRole("dialog")).toBeDefined();
});

test("Ctrl Shift Space opens it, even while typing", () => {
  render(
    <>
      <input aria-label="Somewhere else" />
      <Captured />
    </>,
  );
  fireEvent.keyDown(screen.getByRole("textbox"), {
    code: "Space",
    ctrlKey: true,
    shiftKey: true,
  });

  expect(screen.getByRole("dialog")).toBeDefined();
});

test("the C key can be turned off, and stays off", () => {
  render(<Captured />);
  openBox();
  fireEvent.click(screen.getByRole("checkbox"));
  fireEvent.click(screen.getByRole("button", { name: "Cancel" }));
  cleanup();
  render(<Captured />);

  fireEvent.keyDown(document.body, { key: "c" });

  expect(screen.queryByRole("dialog")).toBeNull();
});

/** True if the browser would ask before closing the window now. */
function asksBeforeClosing() {
  const leave = new Event("beforeunload", { cancelable: true });
  window.dispatchEvent(leave);
  return leave.defaultPrevented;
}

test("closing the window asks first while words are unsaved", async () => {
  fakeApi({ "POST /inbox": STORED });
  render(<Captured />);
  openBox();
  expect(asksBeforeClosing()).toBe(false);
  write("Not yet stored");
  expect(asksBeforeClosing()).toBe(true);

  pressSave();
  await screen.findByText("Saved to the Inbox");

  // The warning is taken away just after the message appears.
  await vi.waitFor(() => {
    expect(asksBeforeClosing()).toBe(false);
  });
});

test("with nothing answering, it is kept and sent once back", async () => {
  setOwner("sam@example.com");
  const answers: Parameters<typeof fakeApi>[0] = { "POST /inbox": "down" };
  const sent = fakeApi(answers);
  render(<Captured />);
  openBox();
  write("on the train");
  pressSave();

  await screen.findByText(/^Kept on this device/);
  expect(thoughtsOf("sam@example.com")).toHaveLength(1);
  answers["POST /inbox"] = STORED;
  fireEvent(window, new Event("online"));

  await vi.waitFor(() => {
    expect(thoughtsOf("sam@example.com")).toHaveLength(0);
  });
  expect(sent.at(-1)?.body).toBe(sent[0]?.body);
  setOwner(null);
});
