export type DayTab = "journal" | "schedule";

interface Props {
  chosen: DayTab;
  entries: number;
  onChoose: (tab: DayTab) => void;
}

/** A narrow screen shows the journal or the schedule, one at a time. */
export function DayTabs({ chosen, entries, onChoose }: Props) {
  const tabs: [DayTab, string][] = [
    ["journal", "Journal"],
    ["schedule", `Schedule (${String(entries)})`],
  ];
  return (
    <div className="day-tabs" role="group" aria-label="Show">
      {tabs.map(([tab, name]) => (
        <button
          key={tab}
          type="button"
          aria-pressed={tab === chosen}
          onClick={() => {
            onChoose(tab);
          }}
        >
          {name}
        </button>
      ))}
    </div>
  );
}
