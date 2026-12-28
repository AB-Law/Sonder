/** The versions, newest first, one entry for each sitting. */
import { useState } from "react";

import type { VersionSummary } from "./historyApi";
import type { Sitting } from "./sittings";
import { when } from "../../shared/when";

interface Choice {
  chosenId: string;
  /** What to call a version besides its time. */
  noteOf: (version: VersionSummary) => string;
  onChoose: (versionId: string) => void;
}

function Entry({ version, ...choice }: Choice & { version: VersionSummary }) {
  return (
    <button
      type="button"
      className="history-entry"
      aria-current={version.id === choice.chosenId}
      onClick={() => {
        choice.onChoose(version.id);
      }}
    >
      <strong>{when(version.created_at)}</strong>
      <span>{choice.noteOf(version)}</span>
    </button>
  );
}

function SittingItem({ sitting, ...choice }: Choice & { sitting: Sitting }) {
  const [open, setOpen] = useState(false);
  const count = sitting.earlier.length;
  return (
    <li>
      <Entry version={sitting.last} {...choice} />
      {count > 0 && (
        <button
          type="button"
          className="history-more"
          aria-expanded={open}
          onClick={() => {
            setOpen(!open);
          }}
        >
          {open ? "Hide" : "Show"} {count} earlier{" "}
          {count === 1 ? "save" : "saves"}
        </button>
      )}
      {open && (
        <ul className="history-earlier">
          {sitting.earlier.map((version) => (
            <li key={version.id}>
              <Entry version={version} {...choice} />
            </li>
          ))}
        </ul>
      )}
    </li>
  );
}

export function VersionList({
  sittings,
  ...choice
}: Choice & { sittings: Sitting[] }) {
  return (
    <section className="history-times" aria-label="Versions">
      <ul>
        {sittings.map((sitting) => (
          // Keyed by its first save, so an open sitting stays open.
          <SittingItem
            key={(sitting.earlier.at(-1) ?? sitting.last).id}
            sitting={sitting}
            {...choice}
          />
        ))}
      </ul>
    </section>
  );
}
