import {
  cleanup,
  fireEvent,
  render,
  screen,
  within,
} from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { fakeApi } from "../../test/fakeApi";
import { AiSettingsScreen } from "./AiSettingsScreen";
import { cloudModelName, monthWords } from "./aiWords";

const KEY = "sk-ant-pretend-0123456789-abcdWXYZ";
const SAVED = { company: "anthropic", last_four: "WXYZ" };
const MODELS = [{ company: "anthropic", model: "claude-haiku-5-5" }];
const NOTE = "11111111-1111-4111-8111-111111111111";

afterEach(cleanup);

interface Situation {
  keys?: (typeof SAVED)[];
  local?: string;
  paused?: boolean;
  jobs?: unknown[];
  runsOn?: "computer" | "cloud" | "own_server";
  hosted?: boolean;
}

function answers(situation: Situation = {}) {
  const { keys, local, paused, jobs, runsOn, hosted } = {
    keys: [],
    local: "running",
    paused: false,
    jobs: [],
    runsOn: "computer",
    hosted: false,
    ...situation,
  };
  const settings = {
    company: "anthropic",
    model: "claude-haiku-5-5",
    keys,
    models: MODELS,
    runs_on: runsOn,
    can_choose_where: !hosted,
    search_model: "",
    search_models: ["text-embedding-3-small"],
  };
  const spending = {
    spent_microdollars: paused ? 5_000_000 : 1_840_000,
    cap_microdollars: 5_000_000,
    paused,
    resets_on: "2027-01-01",
  };
  const status = {
    address: "http://localhost:1234",
    message_type: "openai",
    model: "a/model",
    thinking: "off",
    key_last_four: "",
    confirmed: true,
    state: local,
  };
  return {
    "GET /ai/settings": { status: 200, body: settings },
    "GET /ai/spending": { status: 200, body: spending },
    "GET /ai/local": { status: 200, body: status },
    "GET /ai/jobs": { status: 200, body: jobs },
    "GET /ai/views": {
      status: 200,
      body: { on: true, spent_microdollars: 0 },
    },
  };
}

test("on my computer shows no cloud settings", async () => {
  fakeApi(answers({ keys: [SAVED] }));
  render(<AiSettingsScreen />);

  expect(await screen.findByLabelText("Server address")).toBeDefined();
  expect(screen.queryByLabelText("Service")).toBeNull();
  expect(screen.queryByText("Monthly limit")).toBeNull();
});

test("choosing the cloud saves the choice", async () => {
  const sent = fakeApi({
    ...answers(),
    "PUT /ai/settings/where": { status: 200, body: {} },
  });
  render(<AiSettingsScreen />);
  fireEvent.click(await screen.findByRole("radio", { name: "In the cloud" }));

  await vi.waitFor(() => {
    const put = sent.find((call) => call.path === "/ai/settings/where");
    expect(put?.body).toBe('{"runs_on":"cloud"}');
  });
});

test("a cloud search model is off until it is picked", async () => {
  const sent = fakeApi({
    ...answers({ runsOn: "cloud" }),
    "PUT /ai/settings/search-model": { status: 200, body: {} },
  });
  render(<AiSettingsScreen />);
  const choice = await screen.findByLabelText("Search model");
  expect(choice).toHaveProperty("value", "");

  fireEvent.change(choice, { target: { value: "text-embedding-3-small" } });

  await vi.waitFor(() => {
    const put = sent.find((call) => call.path === "/ai/settings/search-model");
    expect(put?.body).toBe('{"search_model":"text-embedding-3-small"}');
  });
});

test("a hosted server offers no choice and no model of yours", async () => {
  fakeApi(answers({ runsOn: "cloud", hosted: true }));
  render(<AiSettingsScreen />);

  expect(await screen.findByLabelText("Service")).toBeDefined();
  expect(screen.queryByRole("radio")).toBeNull();
  expect(screen.queryByLabelText("Server address")).toBeNull();
  expect(screen.getByText(/Nothing goes to a company/)).toBeDefined();
});

test("without a key it says that is fine and offers no limit", async () => {
  fakeApi(answers({ runsOn: "cloud" }));
  render(<AiSettingsScreen />);

  expect(await screen.findByText(/No key yet/)).toBeDefined();
  expect(
    screen.getByRole("button", { name: "Add Anthropic key" }),
  ).toBeDefined();
  expect(screen.queryByText("Monthly limit")).toBeNull();
});

test("says a saved key was refused, and never shows the key", async () => {
  fakeApi(answers({ runsOn: "cloud" }));
  render(<AiSettingsScreen />);
  fireEvent.click(
    await screen.findByRole("button", { name: "Add Anthropic key" }),
  );
  const box = screen.getByLabelText("Paste the key");
  expect(box.getAttribute("type")).toBe("password");
  fireEvent.change(box, { target: { value: KEY } });

  fakeApi({
    ...answers({ keys: [SAVED], runsOn: "cloud" }),
    "PUT /ai/keys/anthropic": { status: 200, body: SAVED },
    "POST /ai/keys/anthropic/test": {
      status: 200,
      body: { result: "rejected" },
    },
  });
  fireEvent.click(screen.getByRole("button", { name: "Save and test" }));

  expect(
    await screen.findByText(/refused the key that ends in WXYZ/),
  ).toBeDefined();
  expect(document.body.innerHTML).not.toContain(KEY);
  expect(screen.queryByLabelText("Paste the key")).toBeNull();
});

test("says what a text that is not a key is", async () => {
  fakeApi({
    ...answers({ runsOn: "cloud" }),
    "PUT /ai/keys/anthropic": { status: 422 },
  });
  render(<AiSettingsScreen />);
  fireEvent.click(
    await screen.findByRole("button", { name: "Add Anthropic key" }),
  );
  fireEvent.change(screen.getByLabelText("Paste the key"), {
    target: { value: "hello" },
  });
  fireEvent.click(screen.getByRole("button", { name: "Save and test" }));

  expect(
    await screen.findByText(/does not look like an API key/),
  ).toBeDefined();
});

test("says the local model is off and that private notes wait", async () => {
  const job = {
    note_id: NOTE,
    task: "find_things",
    note_name: "Call the plumber",
    status: "waiting",
    failure: "",
    attempts: 0,
  };
  fakeApi(answers({ local: "off", jobs: [job] }));
  render(<AiSettingsScreen />);

  expect(await screen.findByText("Not running")).toBeDefined();
  expect(screen.getByText(/Nothing is sent to the cloud/)).toBeDefined();
  expect(screen.getByText("Waiting for AI on this computer")).toBeDefined();
});

test("names a job that prepares search by meaning", async () => {
  const job = {
    note_id: NOTE,
    task: "embed_note",
    note_name: "Call the plumber",
    status: "waiting",
    failure: "",
    attempts: 0,
  };
  fakeApi(answers({ jobs: [job] }));
  render(<AiSettingsScreen />);

  expect(
    await screen.findByText("Search by meaning: Waiting its turn"),
  ).toBeDefined();
});

test("says the limit is reached and saves a higher one", async () => {
  const sent = fakeApi({
    ...answers({ keys: [SAVED], paused: true, runsOn: "cloud" }),
    "PUT /ai/spending/cap": { status: 200, body: {} },
  });
  render(<AiSettingsScreen />);
  expect(
    await screen.findByText(/paused until 1 January, or until you raise/),
  ).toBeDefined();

  fireEvent.change(screen.getByLabelText("Limit in US dollars"), {
    target: { value: "7.5" },
  });
  const limit = screen.getByRole("region", { name: "Monthly limit" });
  fireEvent.click(within(limit).getByRole("button", { name: "Save" }));

  await vi.waitFor(() => {
    expect(screen.getByText("Limit saved.")).toBeDefined();
  });
  const put = sent.find((call) => call.path === "/ai/spending/cap");
  expect(put?.body).toBe('{"cap_microdollars":7500000}');
});

test("a new address needs a new tick, and saving sends the choice", async () => {
  const sent = fakeApi({
    ...answers(),
    "PUT /ai/local": { status: 200, body: {} },
  });
  render(<AiSettingsScreen />);
  const tick = await screen.findByRole("checkbox", {
    name: /runs on my own computer/,
  });
  expect(tick).toHaveProperty("checked", true);

  fireEvent.change(screen.getByLabelText("Server address"), {
    target: { value: "http://localhost:11434" },
  });
  expect(tick).toHaveProperty("checked", false);
  fireEvent.change(screen.getByLabelText("Thinking"), {
    target: { value: "other" },
  });
  fireEvent.change(screen.getByLabelText("Thinking word"), {
    target: { value: "minimal" },
  });
  const own = screen.getByRole("region", { name: "Model on this computer" });
  fireEvent.click(within(own).getByRole("button", { name: "Save" }));

  await vi.waitFor(() => {
    expect(screen.getByText("Your model is saved.")).toBeDefined();
  });
  const put = sent.find(
    (call) => call.method === "PUT" && call.path === "/ai/local",
  );
  expect(put?.body).toContain('"thinking":"minimal"');
  expect(put?.body).toContain('"confirmed":false');
});

test("offers to try a failed job again", async () => {
  const job = {
    note_id: NOTE,
    task: "find_things",
    note_name: "The lighthouse keeper",
    status: "failed",
    failure: "ModelFailedError",
    attempts: 5,
  };
  const sent = fakeApi({
    ...answers({ jobs: [job] }),
    "POST /ai/jobs/retry": { status: 204 },
  });
  render(<AiSettingsScreen />);
  expect(
    await screen.findByText("Failed after 5 tries: the AI could not answer."),
  ).toBeDefined();

  fireEvent.click(screen.getByRole("button", { name: "Try again" }));

  await vi.waitFor(() => {
    expect(screen.getByText("Trying again.")).toBeDefined();
  });
  expect(sent.some((call) => call.path === "/ai/jobs/retry")).toBe(true);
});

test("offers to try again when the screen does not open", async () => {
  fakeApi({});
  render(<AiSettingsScreen />);

  expect(await screen.findByText("AI settings did not open")).toBeDefined();
});

test("writes model names and months as people read them", () => {
  expect(cloudModelName("claude-haiku-4-5")).toBe("Claude Haiku 4.5");
  expect(cloudModelName("gpt-6-luna")).toBe("GPT-6 Luna (low cost)");
  const spending = {
    spent_microdollars: 0,
    cap_microdollars: 0,
    paused: false,
    resets_on: "2027-01-01",
  };
  expect(monthWords(spending)).toEqual({
    month: "December",
    resets: "1 January",
  });
});
