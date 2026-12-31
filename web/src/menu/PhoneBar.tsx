import { captureKeys, type CaptureControl } from "./captureControl";
import { MenuIcon } from "./MenuIcon";
import { PlaceLink } from "./PlaceLink";
import {
  ASSISTANT,
  EXPLORE,
  HOME,
  INBOX,
  LIBRARY,
  REVIEW,
  SEARCH,
  SETTINGS,
  SPACES,
  TODAY,
  type PlaceId,
} from "./places";
import { useMore } from "./useMore";

interface Props {
  current: PlaceId | null;
  capture: CaptureControl;
}

/** The bar at the bottom of a phone's screen. */
export function PhoneBar({ current, capture }: Props) {
  const { open, toggle, close, area, button } = useMore();

  return (
    <nav className="phone-bar" aria-label="Main">
      <PlaceLink place={TODAY} current={current} onFollow={close} />
      <PlaceLink place={INBOX} current={current} onFollow={close} />
      <button
        type="button"
        className="phone-bar-capture"
        aria-label="Capture"
        aria-keyshortcuts={captureKeys(capture.letter)}
        onClick={() => {
          close();
          capture.open();
        }}
      >
        <MenuIcon shape="capture" />
      </button>
      <PlaceLink place={SEARCH} current={current} onFollow={close} />
      <div ref={area} className="phone-more">
        <button
          ref={button}
          type="button"
          aria-expanded={open}
          aria-current={
            [HOME, LIBRARY, SPACES, EXPLORE, REVIEW, ASSISTANT, SETTINGS].some(
              ({ id }) => id === current,
            )
              ? "true"
              : undefined
          }
          onClick={toggle}
        >
          <MenuIcon shape="more" />
          <span>More</span>
        </button>
        {open && (
          <div className="phone-sheet">
            <PlaceLink place={HOME} current={current} onFollow={close} />
            <PlaceLink place={LIBRARY} current={current} onFollow={close} />
            <PlaceLink place={SPACES} current={current} onFollow={close} />
            <PlaceLink place={EXPLORE} current={current} onFollow={close} />
            <PlaceLink place={REVIEW} current={current} onFollow={close} />
            <PlaceLink place={ASSISTANT} current={current} onFollow={close} />
            <PlaceLink place={SETTINGS} current={current} onFollow={close} />
          </div>
        )}
      </div>
    </nav>
  );
}
