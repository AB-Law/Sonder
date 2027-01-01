/** Hours down the side and one column for each day. */
import type { MouseEvent } from "react";

import { clock, hoursShown, place, when, type Placed } from "./entryTimes";
import type { Entry } from "./scheduleApi";

const HOUR_PIXELS = 48;

interface Props {
  days: string[];
  entries: Entry[];
  /** Today's column gets a line at this hour. */
  now: { day: string; hour: number };
  onAdd: (day: string, hour: number) => void;
  onEdit: (entry: Entry) => void;
}

function Block({
  item,
  first,
  onEdit,
}: {
  item: Placed;
  first: number;
  onEdit: (entry: Entry) => void;
}) {
  const { entry, from, to, lane, lanes } = item;
  return (
    <button
      type="button"
      className="slot-entry"
      aria-label={`${entry.title}, ${when(entry)}`}
      style={{
        top: (from - first) * HOUR_PIXELS + 1,
        height: Math.max((to - from) * HOUR_PIXELS - 3, 20),
        left: `${String((lane / lanes) * 100)}%`,
        width: `calc(${String(100 / lanes)}% - 4px)`,
      }}
      onClick={() => {
        onEdit(entry);
      }}
    >
      {entry.title}
      <span>{when(entry)}</span>
    </button>
  );
}

function Column(props: Props & { day: string; hours: number[] }) {
  const { day, hours, now } = props;
  const first = hours[0] ?? 0;
  // A press on an empty hour adds there. The keyboard uses the Add buttons.
  const press = (event: MouseEvent<HTMLDivElement>) => {
    if (event.target === event.currentTarget) {
      const top = event.currentTarget.getBoundingClientRect().top;
      const hour = Math.floor((event.clientY - top) / HOUR_PIXELS);
      onHour(first + Math.max(hour, 0));
    }
  };
  const onHour = (hour: number) => {
    props.onAdd(day, Math.min(hour, 22));
  };
  return (
    <div
      className="slot-column"
      style={{ height: hours.length * HOUR_PIXELS }}
      onClick={press}
    >
      {place(props.entries.filter((entry) => entry.day === day)).map((item) => (
        <Block
          key={item.entry.id}
          item={item}
          first={first}
          onEdit={props.onEdit}
        />
      ))}
      {now.day === day && now.hour >= first && (
        <div
          className="slot-now"
          style={{ top: (now.hour - first) * HOUR_PIXELS }}
        />
      )}
    </div>
  );
}

export function TimeGrid(props: Props) {
  const hours = hoursShown(props.entries);
  return (
    <div
      className="slots"
      style={{
        gridTemplateColumns: `52px repeat(${String(props.days.length)}, minmax(0, 1fr))`,
      }}
    >
      <div aria-hidden="true">
        {hours.map((hour) => (
          <div key={hour} className="slot-hour" style={{ height: HOUR_PIXELS }}>
            {clock(hour)}
          </div>
        ))}
      </div>
      {props.days.map((day) => (
        <Column key={day} {...props} day={day} hours={hours} />
      ))}
    </div>
  );
}
