import type { Theme } from "../../api/client";

const CHOICES: { value: Theme; label: string }[] = [
  { value: "system", label: "Match this computer" },
  { value: "light", label: "Light" },
  { value: "dark", label: "Dark" },
];

interface Props {
  value: Theme;
  onChange: (value: Theme) => void;
}

export function ThemeChoice({ value, onChange }: Props) {
  return (
    <fieldset>
      <legend className="mb-1 text-sm font-semibold">Theme</legend>
      {CHOICES.map((choice) => (
        <label key={choice.value} className="flex min-h-11 items-center gap-3">
          <input
            type="radio"
            name="theme"
            value={choice.value}
            checked={value === choice.value}
            onChange={() => {
              onChange(choice.value);
            }}
            className="size-5 accent-accent"
          />
          {choice.label}
        </label>
      ))}
    </fieldset>
  );
}
