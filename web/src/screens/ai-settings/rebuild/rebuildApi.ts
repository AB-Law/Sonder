/** The calls for reading everything again, and what the screen shows of them. */
import {
  aiAcceptRebuild,
  aiDiscardRebuild,
  aiGoOnWithRebuild,
  aiRebuildComparison,
  aiRebuildOptions,
  aiRebuildStatus,
  aiSpending,
  aiStartRebuild,
  type Change,
  type Choice,
  type Comparison,
  type RebuildOptions,
  type RebuildStatus,
  type Spending,
} from "../../../api/client";

export type { Change, Choice, Comparison, RebuildOptions, RebuildStatus };

/** What there is to show: not started, under way, or ready to compare. */
export type Found =
  | { kind: "start"; options: RebuildOptions; spending: Spending }
  | {
      kind: "reading";
      status: RebuildStatus;
      options: RebuildOptions;
      spending: Spending;
    }
  | { kind: "compare"; comparison: Comparison; failed: number };

async function readCosts() {
  const [options, spending] = await Promise.all([
    aiRebuildOptions(),
    aiSpending(),
  ]);
  return options.data && spending.data
    ? { options: options.data, spending: spending.data }
    : null;
}

async function readComparison(failed: number): Promise<Found | null> {
  const { data } = await aiRebuildComparison();
  return data ? { kind: "compare", comparison: data, failed } : null;
}

/**
 * `before` is what is on the screen, whose costs are kept while reading goes on,
 * so they are not worked out again and again.
 */
async function readNotReady(
  status: RebuildStatus,
  before?: Found,
): Promise<Found | null> {
  const reading = status.state !== "none";
  const costs =
    reading && before?.kind === "reading" ? before : await readCosts();
  if (!costs) {
    return null;
  }
  const { options, spending } = costs;
  return reading
    ? { kind: "reading", status, options, spending }
    : { kind: "start", options, spending };
}

/** Null if it could not be read. */
export async function readRebuild(before?: Found): Promise<Found | null> {
  const { data: status } = await aiRebuildStatus();
  if (!status) {
    return null;
  }
  return status.state === "ready"
    ? readComparison(status.failed ?? 0)
    : readNotReady(status, before);
}

interface Answered {
  response?: Response | undefined;
}

async function ok(sent: Promise<Answered>): Promise<boolean> {
  return (await sent).response?.ok ?? false;
}

export function start(choice: Choice): Promise<boolean> {
  return ok(aiStartRebuild({ body: { choice } }));
}

export function goOn(): Promise<boolean> {
  return ok(aiGoOnWithRebuild());
}

export function accept(): Promise<boolean> {
  return ok(aiAcceptRebuild());
}

export function discard(): Promise<boolean> {
  return ok(aiDiscardRebuild());
}
