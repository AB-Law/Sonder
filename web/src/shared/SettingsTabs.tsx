/** The two parts of Settings, above each of them. */
import { AI_SETTINGS_ADDRESS } from "./aiSettingsAddress";
import { CHOSEN } from "./controlStyles";

const TABS = [
  // The general part is the preferences screen.
  { id: "general", name: "General", address: "#preferences" },
  { id: "ai", name: "AI", address: AI_SETTINGS_ADDRESS },
];

export function SettingsTabs({ current }: { current: "general" | "ai" }) {
  return (
    <nav aria-label="Settings" className="flex gap-1">
      {TABS.map((tab) => (
        <a
          key={tab.id}
          href={tab.address}
          aria-current={tab.id === current ? "page" : undefined}
          className={`flex min-h-11 items-center rounded-lg px-4 text-sm font-semibold text-quiet ${CHOSEN}`}
        >
          {tab.name}
        </a>
      ))}
    </nav>
  );
}
