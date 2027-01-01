import type { Everything } from "./aiSettingsApi";
import { monthWords } from "./aiWords";

/** What is stopping some AI work, said at the top. */
export function Banners({ settings, spending, local }: Everything) {
  const { runs_on: runsOn, company, keys } = settings;
  const hasKey = keys.some((key) => key.company === company);
  const banners = [
    runsOn === "computer" &&
      local.state !== "running" &&
      "No model on this computer can be used now. Your notes wait for one. Nothing is sent to the cloud instead.",
    runsOn === "cloud" &&
      !hasKey &&
      "No key yet, so no cloud AI reads your notes. Writing works as usual.",
    runsOn === "cloud" &&
      hasKey &&
      spending.paused &&
      `You have reached this month's limit. Cloud AI is paused until ${monthWords(spending).resets}, or until you raise the limit.`,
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
