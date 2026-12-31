/** Old Inbox thoughts and drafts left alone, with "Show more" for the rest. */
import type { UnfinishedIdea, UnfinishedPage } from "../../api/client";
import { BUTTON } from "../../shared/controlStyles";
import { notePath } from "../../shared/noteAddress";
import { Notice } from "../../shared/Notice";
import { RowLink } from "./RowLink";
import { useMoreIdeas } from "./useMoreIdeas";
import { unfinishedReason } from "./words";

function Row({ idea }: { idea: UnfinishedIdea }) {
  return (
    <li className="border-t border-line px-2.5 py-2 wrap-anywhere">
      <RowLink to={notePath(idea.note_id)} name={idea.name} />
      <p className="text-[13px] text-quiet">{unfinishedReason(idea)}</p>
    </li>
  );
}

export function UnfinishedSection({ first }: { first: UnfinishedPage }) {
  const { rest, open, busy, failed, toggle } = useMoreIdeas(first);
  if (first.ideas.length === 0) {
    return null;
  }
  return (
    <section aria-labelledby="unfinished-title">
      <h2 id="unfinished-title" className="mt-8 mb-1.5 text-sm font-semibold">
        Unfinished ideas
      </h2>
      <ul>
        {[...first.ideas, ...(open ? rest : [])].map((idea) => (
          <Row key={idea.note_id} idea={idea} />
        ))}
      </ul>
      {failed && <Notice>The rest did not load. Try again in a moment.</Notice>}
      {first.more && (
        <button
          type="button"
          className={BUTTON}
          aria-expanded={open}
          aria-disabled={busy}
          onClick={() => void toggle()}
        >
          {open ? "Show fewer" : "Show more"}
        </button>
      )}
    </section>
  );
}
