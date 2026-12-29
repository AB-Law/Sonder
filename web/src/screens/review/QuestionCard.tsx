/** One question: what it asks, the two sources and what a yes would do. */
import type { MouseEvent } from "react";

import { AiMark } from "../../shared/AiMark";
import { notePath, openNote } from "../../shared/noteAddress";
import type { Waiting } from "./reviewApi";
import { aboutLine, effectLine } from "./words";

type Side = Waiting["first"];

/** Opens in place, unless the click asks for a new tab or window. */
function open(event: MouseEvent, id: string) {
  if (!event.ctrlKey && !event.metaKey && !event.shiftKey) {
    event.preventDefault();
    openNote(id);
  }
}

function Source({ heading, side }: { heading: string; side: Side }) {
  return (
    <div className="review-side">
      <h3>{heading}</h3>
      {side.notes != null && (
        <p className="text-[13px] text-quiet">
          In {side.notes === 1 ? "1 note" : `${String(side.notes)} notes`}
        </p>
      )}
      <blockquote>“{side.quote}”</blockquote>
      <a
        href={notePath(side.note_id)}
        onClick={(event) => {
          open(event, side.note_id);
        }}
      >
        {side.note_name || "Untitled note"}
      </a>
    </div>
  );
}

function Title({ card }: { card: Waiting }) {
  if (card.about === "items") {
    return <>Are these the same {card.kind}?</>;
  }
  return (
    <>
      Is “{card.first.name}” your note <i>{card.second.name || "Untitled"}</i>?
    </>
  );
}

export function QuestionCard({ card }: { card: Waiting }) {
  const items = card.about === "items";
  return (
    <article className="grid gap-3" aria-labelledby="review-question">
      <p className="text-[13px] text-quiet">
        <AiMark /> {aboutLine(card)}
      </p>
      <h2
        id="review-question"
        className="font-writing text-[28px] leading-tight"
      >
        <Title card={card} />
      </h2>
      {card.reason && <p className="text-quiet">{card.reason}</p>}
      <div className="review-sides">
        <Source
          heading={items ? card.first.name : "In this sentence"}
          side={card.first}
        />
        <Source
          heading={items ? card.second.name : "Your note"}
          side={card.second}
        />
      </div>
      <p className="text-sm">{effectLine(card)}</p>
    </article>
  );
}
