/** Sends a question and puts what comes back into the conversation. */
import {
  assistantAsk,
  type AnsweringPlace,
  type Asked,
} from "../../api/client";
import { change, conversation, type Outcome, type Turn } from "./conversation";

let running: AbortController | null = null;
let lastId = 0;

async function send(asked: Asked, signal: AbortSignal): Promise<Outcome> {
  try {
    const { data, error } = await assistantAsk({ body: asked, signal });
    if (data) {
      return { kind: "answered", reply: data };
    }
    if ("reason" in error) {
      return { kind: "refused", reason: error.reason, detail: error.detail };
    }
    return { kind: "failed" };
  } catch {
    return { kind: "failed" };
  }
}

/** Does nothing if the turn has gone, such as after another world was chosen. */
function settle(id: number, outcome: Outcome): void {
  const { turns, follows } = conversation();
  if (!turns.some((turn) => turn.id === id)) {
    return;
  }
  const next =
    outcome.kind === "answered" ? (outcome.reply.turn_id ?? follows) : follows;
  change({
    follows: next,
    turns: turns.map((turn) => (turn.id === id ? { ...turn, outcome } : turn)),
  });
}

export interface Wanted {
  question: string;
  place: AnsweringPlace;
  who: string;
}

export async function ask({ question, place, who }: Wanted): Promise<void> {
  const { turns, follows, world } = conversation();
  lastId += 1;
  const id = lastId;
  const turn: Turn = {
    id,
    question,
    place,
    who,
    world: world.name,
    outcome: { kind: "working" },
  };
  change({ turns: [...turns, turn], switched: false });
  const stopper = new AbortController();
  running = stopper;
  const asked: Asked = {
    question,
    place,
    follows,
    ...(world.id !== null && { world_id: world.id }),
  };
  const outcome = await send(asked, stopper.signal);
  if (!stopper.signal.aborted) {
    settle(id, outcome);
  }
}

/** Gives up waiting for the answer being worked on. */
export function stop(): void {
  running?.abort();
  const working = conversation().turns.find(
    (turn) => turn.outcome.kind === "working",
  );
  if (working) {
    settle(working.id, { kind: "stopped" });
  }
}

/** Takes the last question back out, to ask it again. */
export function askAgain(wanted: Wanted): void {
  change({ turns: conversation().turns.slice(0, -1) });
  void ask(wanted);
}

export function askAfresh(wanted: Wanted): void {
  change({ turns: [], follows: null });
  void ask(wanted);
}
