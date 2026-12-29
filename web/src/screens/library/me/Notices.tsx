/** What AI is doing, above the connections. */
import { AI_SETTINGS_ADDRESS } from "../../../shared/aiSettingsAddress";
import type { Me } from "./meApi";

const BOX = "rounded-[10px] border border-control px-4 py-3";

function Settings() {
  return (
    <a href={AI_SETTINGS_ADDRESS} className="text-accent underline">
      Open AI settings
    </a>
  );
}

function AiState({ running, waiting }: Pick<Me, "running" | "waiting">) {
  if (running === "none") {
    return (
      <p role="status" className={BOX}>
        No AI is running, so nothing new can be compared. <Settings />
      </p>
    );
  }
  if (running === "local-off") {
    return (
      <p role="status" className={BOX}>
        AI on this computer is not running, so{" "}
        <strong>private notes are not included</strong>. Only notes that cloud
        AI may read are compared.
      </p>
    );
  }
  return waiting ? (
    <p role="status" className={BOX}>
      Looking through your notes…
    </p>
  ) : null;
}

export function Notices({ me }: { me: Me }) {
  return (
    <>
      <AiState running={me.running} waiting={me.waiting} />
      {me.failed && (
        <p role="status" className={BOX}>
          Some notes could not be compared. <Settings />
        </p>
      )}
    </>
  );
}
