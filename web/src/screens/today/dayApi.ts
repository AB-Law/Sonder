/** The daily page calls, with each reply turned into what the screen cares about. */
import {
  dailyPagesOpenDay,
  dailyPagesToday,
  dailyPagesWrittenDays,
  type DailyPage,
} from "../../api/client";

export type Opened =
  | { kind: "ready"; page: DailyPage }
  | { kind: "no-time-zone" }
  | { kind: "failed" };

/** `asked` is a date, or "today". */
export async function openPage(asked: string): Promise<Opened> {
  const { data, response } =
    asked === "today"
      ? await dailyPagesToday()
      : await dailyPagesOpenDay({ path: { day: asked } });
  if (data) {
    return { kind: "ready", page: data };
  }
  return { kind: response?.status === 409 ? "no-time-zone" : "failed" };
}

/** No days when nothing answers: the dots are a help, not needed to write. */
export async function writtenDays(
  first: string,
  last: string,
): Promise<string[]> {
  const { data } = await dailyPagesWrittenDays({ query: { first, last } });
  return data?.days ?? [];
}
