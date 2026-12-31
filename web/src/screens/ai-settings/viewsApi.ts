/** The calls for "Finding your views": the switch and its cost. */
import {
  aiTurnViewFinding,
  aiViewFinding,
  type ViewFinding,
} from "../../api/client";

/** Null if it could not be read. */
export async function readViewFinding(): Promise<ViewFinding | null> {
  const { data } = await aiViewFinding();
  return data ?? null;
}

export async function turnViewFinding(on: boolean): Promise<boolean> {
  const { response } = await aiTurnViewFinding({ body: { on } });
  return response?.ok ?? false;
}
