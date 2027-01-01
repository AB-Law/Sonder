/** The AI settings screen's calls. A key is sent once and never read back. */
import {
  aiChooseLocalModel,
  aiChooseModel,
  aiChooseSearch,
  aiChooseWhere,
  aiCurrentSettings,
  aiLocalModels,
  aiLocalStatus,
  aiRemoveKey,
  aiRetry,
  aiSaveKey,
  aiSetCap,
  aiSpending,
  aiTestKey,
  aiTestLocalModel,
  aiUnfinished,
  type AiJob,
  type AiSettings,
  type Company,
  type KeyCheckResult,
  type LocalStatus,
  type RunsOn,
  type ServerChoice,
  type Spending,
} from "../../api/client";

export interface Everything {
  settings: AiSettings;
  spending: Spending;
  local: LocalStatus;
  jobs: AiJob[];
}

/** Null if any part could not be read. */
export async function readEverything(): Promise<Everything | null> {
  const [settings, spending, local, jobs] = await Promise.all([
    aiCurrentSettings(),
    aiSpending(),
    aiLocalStatus(),
    aiUnfinished(),
  ]);
  if (!settings.data || !spending.data || !local.data || !jobs.data) {
    return null;
  }
  return {
    settings: settings.data,
    spending: spending.data,
    local: local.data,
    jobs: jobs.data,
  };
}

export type KeySaved = "saved" | "not-a-key" | "failed";

export async function saveKey(
  company: Company,
  key: string,
): Promise<KeySaved> {
  const { response } = await aiSaveKey({ path: { company }, body: { key } });
  if (response?.ok) {
    return "saved";
  }
  return response?.status === 422 ? "not-a-key" : "failed";
}

/** "unreadable" means the key has to be entered again. */
export async function testKey(
  company: Company,
): Promise<KeyCheckResult | "unreadable"> {
  const { data, response } = await aiTestKey({ path: { company } });
  if (data) {
    return data.result;
  }
  return response?.status === 409 ? "unreadable" : "failed";
}

export async function removeKey(company: Company): Promise<boolean> {
  return (await aiRemoveKey({ path: { company } })).response?.ok ?? false;
}

/** Saved keys are kept whatever is chosen. */
export async function chooseWhere(runsOn: RunsOn): Promise<boolean> {
  const { response } = await aiChooseWhere({ body: { runs_on: runsOn } });
  return response?.ok ?? false;
}

/** An empty model means bge-m3, which costs nothing. */
export async function chooseSearchModel(model: string): Promise<boolean> {
  const { response } = await aiChooseSearch({ body: { search_model: model } });
  return response?.ok ?? false;
}

/** An empty model means the company's default one. */
export async function chooseModel(
  company: Company,
  model: string,
): Promise<boolean> {
  const { response } = await aiChooseModel({ body: { company, model } });
  return response?.ok ?? false;
}

export async function chooseLocalModel(body: ServerChoice): Promise<boolean> {
  const { response } = await aiChooseLocalModel({ body });
  return response?.ok ?? false;
}

/** Null when the address gave no list. */
export async function findModels(
  address: string,
  key: string,
): Promise<string[] | null> {
  const { data } = await aiLocalModels({
    body: { address, key: key || null },
  });
  return data?.models ?? null;
}

/** Null when the server would not try it. No note text is sent. */
export async function testModel(
  body: ServerChoice,
): Promise<KeyCheckResult | null> {
  const { data } = await aiTestLocalModel({ body });
  return data?.result ?? null;
}

export async function setCap(cap: number): Promise<boolean> {
  const { response } = await aiSetCap({ body: { cap_microdollars: cap } });
  return response?.ok ?? false;
}

export async function retryJob({ note_id, task }: AiJob): Promise<boolean> {
  const { response } = await aiRetry({ body: { note_id, task } });
  return response?.ok ?? false;
}
