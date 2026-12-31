import { openDay } from "../../shared/todayAddress";
import { format, weekOf } from "../../shared/dates";
import { DayButton } from "./DayButton";
import { useWritten } from "./useWritten";

interface Props {
  day: string;
  today: string;
  changed: ReadonlyMap<string, boolean>;
}

export function Week({ day, today, changed }: Props) {
  const days = weekOf(day);
  const written = useWritten([days[0] ?? day, days[6] ?? day], day, changed);

  return (
    <div className="week" role="group" aria-label="This week">
      {days.map((each) => {
        const short = format(each, { weekday: "short" });
        return (
          <DayButton
            key={each}
            name={`${short} ${format(each, { day: "numeric", month: "long" })}`}
            written={written(each)}
            chosen={each === day}
            ahead={each > today}
            onOpen={() => {
              openDay(each);
            }}
          >
            {short} <strong>{format(each, { day: "numeric" })}</strong>
          </DayButton>
        );
      })}
    </div>
  );
}
