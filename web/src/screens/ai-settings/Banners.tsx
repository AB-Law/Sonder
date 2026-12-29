import type { Everything } from "./aiSettingsApi";
import { monthWords } from "./aiWords";

/** What is stopping some AI work, said at the top. */
export function Banners({ settings, spending, local }: Everything) {
  const banners = [
    settings.keys.length === 0 &&
      "No cloud AI is set up. That is fine: add a key only if you want one.",
    settings.keys.length > 0 &&
      spending.paused &&
      `You have reached this month's limit. Cloud AI is paused until ${monthWords(spending).resets}, or until you raise the limit. AI on this computer still works.`,
    local.state !== "running" &&
      "No model on this computer can be used now. Private notes wait for one. They are never sent to the cloud instead.",
  ].filter((words) => words !== false);

  return banners.map((words) => (
    <p
      key={words}
      role="status"
      className="rounded-[10px] border border-line bg-panel px-3.5 py-3"
    >
      {words}
    </p>
  ));
}
