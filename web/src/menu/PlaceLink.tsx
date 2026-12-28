import { MenuIcon } from "./MenuIcon";
import { follow } from "./navigation";
import type { Place, PlaceId } from "./places";

interface Props {
  place: Place;
  current: PlaceId | null;
  /** The side panel shows the keys; the phone has no keyboard to press. */
  withKeys?: boolean;
  className?: string;
  onFollow?: () => void;
}

export function PlaceLink(props: Props) {
  const { place, current, withKeys, className, onFollow } = props;
  const keys = withKeys ? place.keys : undefined;

  return (
    <a
      href={place.address}
      className={className}
      aria-current={current === place.id ? "page" : undefined}
      aria-keyshortcuts={keys?.told}
      onClick={(event) => {
        follow(event, place.address);
        onFollow?.();
      }}
    >
      <MenuIcon shape={place.id} />
      <span>{place.name}</span>
      {keys && <kbd aria-hidden="true">{keys.shown}</kbd>}
    </a>
  );
}
