import { useId } from "react";

interface Props {
  name: string;
  meaning: string;
  checked: boolean;
  /** It stays focusable, but a press changes nothing. */
  stuck: boolean;
  onPress: () => void;
}

/** One setting that is on or off. */
export function SettingSwitch(props: Props) {
  const id = useId();
  return (
    <label className="flex cursor-pointer items-start gap-3">
      <input
        type="checkbox"
        role="switch"
        className="space-switch"
        checked={props.checked}
        aria-disabled={props.stuck}
        aria-labelledby={`${id}-name`}
        aria-describedby={`${id}-means`}
        onChange={() => {
          if (!props.stuck) {
            props.onPress();
          }
        }}
      />
      <span className="grid">
        <strong id={`${id}-name`} className="text-sm">
          {props.name}
        </strong>
        <small id={`${id}-means`} className="text-[13px] text-quiet">
          {props.meaning}
        </small>
      </span>
    </label>
  );
}
