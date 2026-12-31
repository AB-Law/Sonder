import { execFileSync } from "node:child_process";

/** There is no model here, so what one would find is stored directly. */
export function connect(note: string, other: string, reason: string) {
  execFileSync(
    "uv",
    [
      "run",
      "--frozen",
      "python",
      "-m",
      "tests.e2e_connections",
      note,
      other,
      reason,
    ],
    { cwd: "../server" },
  );
}
