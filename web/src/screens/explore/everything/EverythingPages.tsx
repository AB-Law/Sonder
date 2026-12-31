/** The other pages: of the groups, or of the open group's notes. */
import type { Everything } from "./everythingApi";
import type { Controls } from "./useEverything";

interface PagesProps {
  words: string;
  first: string;
  onFirst: (() => void) | null;
  onNext: (() => void) | null;
}

function Pages({ words, first, onFirst, onNext }: PagesProps) {
  if (!onFirst && !onNext) {
    return null;
  }
  return (
    <div className="graph-more">
      <p role="status">{words}</p>
      {onFirst && (
        <button type="button" className="graph-tool" onClick={onFirst}>
          {first}
        </button>
      )}
      {onNext && (
        <button type="button" className="graph-tool" onClick={onNext}>
          Show the next ones
        </button>
      )}
    </div>
  );
}

export function EverythingPages({
  shown,
  controls,
}: {
  shown: Everything;
  controls: Controls;
}) {
  const { opened, groups, asked } = shown;
  if (opened) {
    const { id, count } = opened.group;
    const { next } = opened;
    const after = asked.open?.after ?? 0;
    return (
      <Pages
        words={`Showing ${String(opened.notes.length)} of ${String(count)} notes in this group, the best linked first.`}
        first="Back to the best linked"
        onFirst={
          after > 0
            ? () => {
                controls.showNotes(id, 0);
              }
            : null
        }
        onNext={
          next === null
            ? null
            : () => {
                controls.showNotes(id, next);
              }
        }
      />
    );
  }
  const { next, total } = groups;
  return (
    <Pages
      words={`Showing ${String(groups.groups.length)} of ${String(total)} groups, the largest first.`}
      first="Back to the largest"
      onFirst={
        asked.after > 0
          ? () => {
              controls.showGroups(0);
            }
          : null
      }
      onNext={
        next === null
          ? null
          : () => {
              controls.showGroups(next);
            }
      }
    />
  );
}
