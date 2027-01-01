/** The journal's side of a day. A day ahead has none yet. */
import { useState, type ComponentProps } from "react";

import { JournalPage, type Slots } from "./JournalPage";

type PageProps = ComponentProps<typeof JournalPage>;

interface Props extends Omit<PageProps, "slots"> {
  heading: string;
  ahead: boolean;
  slots: Omit<Slots, "aboutSlot">;
}

export function Journal({ heading, ahead, slots, ...page }: Props) {
  // Who may read the page is the editor's to say.
  const [aboutSlot, setAboutSlot] = useState<HTMLSpanElement | null>(null);
  return (
    <div className="note-writing">
      <div className="note-column">
        <h1 className="day-title">{heading}</h1>
        {ahead ? (
          <p className="day-about">The journal opens on the day.</p>
        ) : (
          <>
            <p className="day-about">
              <span>Journal</span>
              <span ref={setAboutSlot} />
            </p>
            <JournalPage {...page} slots={{ ...slots, aboutSlot }} />
          </>
        )}
      </div>
    </div>
  );
}
