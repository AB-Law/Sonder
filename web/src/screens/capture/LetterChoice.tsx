interface Props {
  on: boolean;
  onChoose: (on: boolean) => void;
}

/** Turns the single-letter shortcut off and on. */
export function LetterChoice({ on, onChoose }: Props) {
  return (
    <label className="flex min-h-11 items-center gap-2 text-sm text-quiet">
      <input
        type="checkbox"
        checked={on}
        onChange={(event) => {
          onChoose(event.target.checked);
        }}
      />
      Open with the C key (Ctrl Shift Space always works)
    </label>
  );
}
