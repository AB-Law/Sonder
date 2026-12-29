/** "Suggested space", beside the space choice, to accept or dismiss. */
import { useEffect, useState } from "react";

import {
  dismissSuggestion,
  suggestedSpace,
  type SuggestedSpace,
} from "./spaceSuggestionApi";

interface Props {
  noteId: string;
  onAccept: (spaceId: string) => void;
  /** The buttons go, so the focus has to be put somewhere. */
  onGone: () => void;
  buttonClass: string;
}

/** Shows nothing when Sonder is not sure: a suggestion is only ever extra. */
export function SpaceSuggestion(props: Props) {
  const { noteId, onAccept, onGone, buttonClass } = props;
  const [space, setSpace] = useState<SuggestedSpace | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let wanted = true;
    void suggestedSpace(noteId)
      .catch(() => null)
      .then((found) => {
        if (wanted) {
          setSpace(found);
        }
      });
    return () => {
      wanted = false;
    };
  }, [noteId]);

  if (!space) {
    return null;
  }

  async function dismiss(dismissed: SuggestedSpace) {
    if (await dismissSuggestion(noteId, dismissed.id)) {
      onGone();
      setSpace(null);
    } else {
      setFailed(true);
    }
  }

  return (
    <div role="group" aria-label="Suggested space">
      <p>Suggested space: {space.name}</p>
      <button
        type="button"
        className={buttonClass}
        aria-label={`Accept ${space.name}`}
        onClick={() => {
          onAccept(space.id);
        }}
      >
        Accept
      </button>{" "}
      <button
        type="button"
        className={buttonClass}
        aria-label={`Dismiss ${space.name}`}
        onClick={() => void dismiss(space)}
      >
        Dismiss
      </button>
      {failed && <p role="alert">That was not saved. Try again.</p>}
    </div>
  );
}
