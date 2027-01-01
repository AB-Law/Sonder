/** How much is waiting in the Inbox, and the newest of it. */
import { INBOX_ADDRESS } from "../../shared/inboxAddress";
import { useLoad } from "../../shared/useLoad";
import { readWaiting } from "./homeApi";
import { followInApp, RowLink } from "./RowLink";
import { notePath } from "../../shared/noteAddress";

const SHOWN = 3;

interface Props {
  /** Thoughts already listed elsewhere on the page, not to be named twice. */
  listed: string[];
}

/** Nothing at all while nothing waits, or while it cannot be read. */
export function InboxSection({ listed }: Props) {
  const { state } = useLoad(readWaiting);
  if (state.kind !== "ready" || state.value.length === 0) {
    return null;
  }
  const inbox = `/${INBOX_ADDRESS}`;
  const newest = state.value
    .filter((thought) => !listed.includes(thought.note_id))
    .slice(0, SHOWN);
  return (
    <section aria-labelledby="waiting-title">
      <h2 id="waiting-title" className="mt-8 mb-1.5 text-sm font-semibold">
        Waiting in your Inbox · {state.value.length}
      </h2>
      <ul>
        {newest.map((thought) => (
          <li
            key={thought.note_id}
            className="border-t border-line px-2.5 py-1 wrap-anywhere"
          >
            <RowLink
              to={notePath(thought.note_id)}
              name={thought.words.trim().split("\n")[0] ?? ""}
            />
          </li>
        ))}
      </ul>
      <a
        href={inbox}
        className="flex min-h-11 items-center px-2.5 text-accent underline"
        onClick={(event) => {
          followInApp(event, inbox);
        }}
      >
        Sort them
      </a>
    </section>
  );
}
