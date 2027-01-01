/** The calls of the "Me" page: what was found, and keeping or rejecting one. */
import {
  aiCurrentSettings,
  aiLocalStatus,
  connectionsChooseConnection,
  connectionsListConnections,
  type Connection,
  type ConnectionChoice,
  type Source,
} from "../../../api/client";
import { savesDone } from "../../../shared/pendingSaves";

export type { Connection, ConnectionChoice, Source };

/** Which AI can compare notes now. */
export type Running = "both" | "local-off" | "none";

export interface Me {
  waiting: boolean;
  failed: boolean;
  running: Running;
  connections: Connection[];
  sources: Map<string, Source>;
}

/** Null if the status of either AI could not be read. */
async function readRunning(): Promise<Running | null> {
  const [local, settings] = await Promise.all([
    aiLocalStatus(),
    aiCurrentSettings(),
  ]);
  if (!local.data || !settings.data) {
    return null;
  }
  if (local.data.state === "running") {
    return "both";
  }
  return settings.data.keys.length > 0 ? "local-off" : "none";
}

export async function readMe(): Promise<Me | null> {
  await savesDone();
  const [{ data }, running] = await Promise.all([
    connectionsListConnections(),
    readRunning(),
  ]);
  if (!data || !running) {
    return null;
  }
  const { waiting, failed, connections, sources } = data;
  return {
    waiting,
    failed,
    running,
    connections,
    sources: new Map(sources.map((source) => [source.note_id, source])),
  };
}

export async function choose(
  id: string,
  state: ConnectionChoice,
): Promise<boolean> {
  const { response } = await connectionsChooseConnection({
    path: { connection_id: id },
    body: { state },
  });
  return response?.ok ?? false;
}
