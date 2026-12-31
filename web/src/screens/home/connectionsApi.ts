/** The connections from "Me" that Home shows. */
import {
  aiLocalStatus,
  homeReadConnections,
  type Connection,
} from "../../api/client";

/** Null when they could not be read. */
export async function readConnections(): Promise<Connection[] | null> {
  // Without an answer, AI on this computer counts as off, which shows less.
  const local = await aiLocalStatus();
  const { data } = await homeReadConnections({
    query: { local_runs: local.data?.state === "running" },
  });
  return data?.connections ?? null;
}
