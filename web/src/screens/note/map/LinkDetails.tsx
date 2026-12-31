/** One link: who made it, the sentence it came from, and changing it. */
import { AiMark } from "../../../shared/AiMark";
import { notePath, openNote } from "../../../shared/noteAddress";
import { linkedSentence } from "../../../shared/linkedSentence";
import { asKind, KINDS } from "../../../shared/linkKinds";
import { otherName, phrase, type MapLink } from "./links";
import { openSentence } from "./openSentence";
import type { LinkChanges } from "./useLinks";

interface Props {
  each: MapLink;
  noteName: string;
  changes: LinkChanges;
  onClose: () => void;
}

function Sentence({ each, noteName }: Pick<Props, "each" | "noteName">) {
  const { source } = each;
  if (source.kind !== "sentence") {
    return (
      <p className="map-note">
        {source.kind === "gone"
          ? "The paragraph it came from has been removed."
          : "It has no sentence: it was not made in the text."}
      </p>
    );
  }
  // The words of the link are the name of the note it goes to.
  const target = each.incoming ? noteName : (each.otherName ?? "");
  const { before, link, after } = linkedSentence(source.text, target);
  return (
    <>
      <blockquote className="map-quote">
        “{before}
        {link && <mark>{link}</mark>}
        {after}”
      </blockquote>
      <p className="map-note">
        In {each.incoming ? otherName(each) : noteName || "Untitled"}
      </p>
      <button
        type="button"
        className="map-tool"
        onClick={() => {
          openSentence(each, source.passageId);
        }}
      >
        Open the sentence
      </button>
    </>
  );
}

/** A link in the text would only be made again, so it is removed there. */
function Removal({ each, changes }: Pick<Props, "each" | "changes">) {
  // An AI link was never in the text, whatever paragraph it came from.
  if (each.source.kind === "sentence" && each.link.origin !== "ai") {
    return <p className="map-note">In the text: remove it there.</p>;
  }
  return (
    <button
      type="button"
      className="map-tool"
      aria-label={`Remove link ${each.incoming ? "from" : "to"} ${otherName(each)}`}
      onClick={() => {
        changes.remove(each.link.id);
      }}
    >
      Remove link
    </button>
  );
}

function Kind({ each, changes }: Pick<Props, "each" | "changes">) {
  return (
    <label className="map-note">
      {each.incoming ? "It says it" : "This note"}
      <select
        className="map-field"
        aria-label={
          each.incoming
            ? `How ${otherName(each)} relates to this note`
            : `How this note relates to ${otherName(each)}`
        }
        value={each.link.kind}
        onChange={(event) => {
          const kind = asKind(event.target.value);
          if (kind) {
            changes.rename(each.link.id, kind);
          }
        }}
      >
        {Object.entries(KINDS).map(([kind, words]) => (
          <option key={kind} value={kind}>
            {words}
          </option>
        ))}
      </select>
    </label>
  );
}

function OtherNote({ each }: { each: MapLink }) {
  if (each.otherName === null) {
    return <p className="map-note">The other note was deleted.</p>;
  }
  return (
    <a
      href={notePath(each.otherId)}
      className="text-accent underline"
      onClick={(event) => {
        event.preventDefault();
        openNote(each.otherId);
      }}
    >
      Open {otherName(each)}
    </a>
  );
}

export function LinkDetails({ each, noteName, changes, onClose }: Props) {
  return (
    <section
      className="map-picked"
      aria-label="Link"
      onKeyDown={(event) => {
        if (event.key === "Escape") {
          onClose();
        }
      }}
    >
      <button type="button" className="map-tool" autoFocus onClick={onClose}>
        Close
      </button>
      <h2>{phrase(each, noteName)}</h2>
      <p>
        {each.link.origin === "ai" ? (
          <>
            <AiMark /> AI made this link.
          </>
        ) : (
          "You made this link."
        )}
      </p>
      <Sentence each={each} noteName={noteName} />
      <OtherNote each={each} />
      <Kind each={each} changes={changes} />
      <Removal each={each} changes={changes} />
    </section>
  );
}
