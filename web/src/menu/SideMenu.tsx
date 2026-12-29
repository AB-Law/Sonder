import { captureKeys, type CaptureControl } from "./captureControl";
import { MenuIcon } from "./MenuIcon";
import { follow } from "./navigation";
import { PlaceLink } from "./PlaceLink";
import {
  INBOX,
  LIBRARY,
  REVIEW,
  SEARCH,
  SETTINGS,
  SPACES,
  START_ADDRESS,
  TODAY,
  type PlaceId,
} from "./places";

interface Props {
  id: string;
  shown: boolean;
  current: PlaceId | null;
  capture: CaptureControl;
}

/** The panel on the left of a computer's screen. */
export function SideMenu({ id, shown, current, capture }: Props) {
  return (
    <nav id={id} className="side-menu" aria-label="Main" hidden={!shown}>
      <a
        href={START_ADDRESS}
        className="side-menu-brand"
        onClick={(event) => {
          follow(event, START_ADDRESS);
        }}
      >
        Sonder
      </a>
      <button
        type="button"
        className="side-menu-capture"
        aria-keyshortcuts={captureKeys(capture.letter)}
        onClick={capture.open}
      >
        <MenuIcon shape="capture" />
        <span>Capture</span>
        {capture.letter && <kbd aria-hidden="true">C</kbd>}
      </button>
      {[TODAY, INBOX, LIBRARY, SPACES, REVIEW, SEARCH].map((place) => (
        <PlaceLink key={place.id} place={place} current={current} withKeys />
      ))}
      <PlaceLink
        place={SETTINGS}
        current={current}
        className="side-menu-settings"
      />
    </nav>
  );
}
