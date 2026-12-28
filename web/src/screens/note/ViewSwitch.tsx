import type { View } from "../../shared/viewAddress";

const NAMES: Record<View, string> = {
  write: "Write",
  split: "Split",
  map: "Map",
};

interface Props {
  view: View;
  /** Half a narrow screen is too little for either side. */
  narrow: boolean;
  onChange: (view: View) => void;
}

export function ViewSwitch({ view, narrow, onChange }: Props) {
  const views: View[] = narrow ? ["write", "map"] : ["write", "split", "map"];
  return (
    <div className="note-views" role="group" aria-label="View">
      {views.map((one) => (
        <button
          key={one}
          type="button"
          aria-pressed={one === view}
          onClick={() => {
            if (one !== view) {
              onChange(one);
            }
          }}
        >
          {NAMES[one]}
        </button>
      ))}
    </div>
  );
}
