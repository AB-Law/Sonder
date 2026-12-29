/** One link: what it says, the note it goes to, and removing it. */
import type { LinkKind, OutgoingLink } from "../../../api/client";
import { AiMark } from "../../../shared/AiMark";
import { notePath, openNote } from "../../../shared/noteAddress";
import { asKind, KINDS } from "./kinds";

export interface LinkChanges {
  rename: (linkId: string, kind: LinkKind) => void;
  remove: (linkId: string) => void;
}

interface Props {
  outgoing: OutgoingLink;
  changes: LinkChanges;
  autoFocus?: boolean;
}

function Target({ id, name }: { id: string; name: string | null }) {
  if (name === null) {
    return <span className="text-quiet">Deleted note</span>;
  }
  return (
    <a
      href={notePath(id)}
      className="text-accent underline"
      onClick={(event) => {
        event.preventDefault();
        openNote(id);
      }}
    >
      {name || "Untitled"}
    </a>
  );
}

interface RemovalProps {
  link: OutgoingLink["link"];
  name: string;
  changes: LinkChanges;
}

/** A link in the text would only be made again, so it is removed there. */
function Removal({ link, name, changes }: RemovalProps) {
  // An AI link was never in the text, whatever paragraph it came from.
  if (link.passage_id !== null && link.origin !== "ai") {
    return (
      <span className="text-sm text-quiet">In the text: remove it there</span>
    );
  }
  return (
    <button
      type="button"
      className="map-tool"
      aria-label={`Remove link to ${name}`}
      onClick={() => {
        changes.remove(link.id);
      }}
    >
      Remove
    </button>
  );
}

export function LinkRow({ outgoing, changes, autoFocus = false }: Props) {
  const { link, target_name } = outgoing;
  const name = target_name ?? "a deleted note";
  return (
    <div className="map-row">
      {link.origin === "ai" && <AiMark />}
      <span>This note</span>
      <select
        className="map-field"
        aria-label={`How this note relates to ${name || "Untitled"}`}
        autoFocus={autoFocus}
        value={link.kind}
        onChange={(event) => {
          const kind = asKind(event.target.value);
          if (kind) {
            changes.rename(link.id, kind);
          }
        }}
      >
        {Object.entries(KINDS).map(([kind, words]) => (
          <option key={kind} value={kind}>
            {words}
          </option>
        ))}
      </select>
      <Target id={link.to_note_id} name={target_name} />
      <Removal link={link} name={name || "Untitled"} changes={changes} />
    </div>
  );
}
