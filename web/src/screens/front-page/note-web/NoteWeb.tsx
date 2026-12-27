import { useRef } from "react";

import { useMediaQuery } from "../../../shared/useMediaQuery";
import { ComingLater } from "../sections/ComingLater";
import { SECTION_GAP, SECTION_TITLE, WRAP } from "../layout";
import { Controls } from "./Controls";
import { Links } from "./Links";
import { NOTES, type Note } from "./notes";
import "./noteWeb.css";
import { useGrowth } from "./useGrowth";

/** Example notes that link up as a year of writing goes by. */
export function NoteWeb() {
  const web = useRef<HTMLDivElement>(null);
  const phone = useMediaQuery("(max-width: 640px)");
  const still = useMediaQuery("(prefers-reduced-motion: reduce)");
  const growth = useGrowth(web, still);
  const place = (note: Note) => (phone ? note.phone : note.at);

  return (
    <section id="grow" className={`${WRAP} ${SECTION_GAP}`}>
      <h2 className={SECTION_TITLE}>Keep writing. Watch it grow.</h2>
      <p className="mt-3">
        <ComingLater />
      </p>
      <div ref={web} className={`note-web ${growth.paused ? "paused" : ""}`}>
        <Links place={place} stage={growth.stage} chosen={growth.chosen} />
        {NOTES.map((note, index) => {
          const spot = place(note);
          return (
            spot && (
              <button
                key={note.title}
                type="button"
                aria-pressed={index === growth.chosen}
                onClick={() => {
                  growth.toggleNote(index);
                }}
                className={`${note.kind.toLowerCase()} ${note.from <= growth.stage ? "shown" : ""}`}
                style={{
                  left: `${String(spot[0])}%`,
                  top: `${String(spot[1])}%`,
                }}
              >
                <strong>{note.title}</strong>
                <small>{note.kind}</small>
              </button>
            )
          );
        })}
      </div>
      <Controls growth={growth} still={still} />
      <p className="mt-2 text-sm text-quiet">
        Example notes. Select one to see the sentence behind its links.
      </p>
    </section>
  );
}
