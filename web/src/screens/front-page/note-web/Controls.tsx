import { NOTES, STAGES } from "./notes";
import type { Growth } from "./useGrowth";

/** The four stages, what the picture says now, and a way to stop it moving. */
export function Controls({
  growth,
  still,
}: {
  growth: Growth;
  still: boolean;
}) {
  const quote =
    growth.chosen === null ? undefined : NOTES[growth.chosen]?.quote;

  return (
    <div className="flex min-h-18 flex-wrap items-center gap-x-7 gap-y-3">
      <div
        role="group"
        aria-label="How long you have been writing"
        className="flex rounded-[10px] bg-panel p-[3px] max-sm:w-full"
      >
        {STAGES.map(({ name }, index) => (
          <button
            key={name}
            type="button"
            aria-pressed={index === growth.stage}
            onClick={() => {
              growth.showStage(index);
            }}
            className="min-h-11 cursor-pointer rounded-lg px-3.5 text-sm font-medium text-quiet aria-pressed:bg-selected aria-pressed:font-semibold aria-pressed:text-accent max-sm:flex-1 max-sm:px-1 max-sm:text-[13px]"
          >
            {name}
          </button>
        ))}
      </div>
      <p
        aria-live="polite"
        className="flex-[1_1_320px] font-display text-2xl leading-tight max-sm:min-h-15 max-sm:basis-full"
      >
        {quote ? `“${quote}”` : STAGES[growth.stage]?.caption}
      </p>
      {!still && (
        <button
          type="button"
          onClick={growth.togglePause}
          className="min-h-11 cursor-pointer text-[15px] font-medium text-quiet hover:text-ink"
        >
          {growth.paused ? "Play motion" : "Pause motion"}
        </button>
      )}
    </div>
  );
}
