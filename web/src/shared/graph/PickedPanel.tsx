/** The chosen note or link: what it is, and where to go from it. */
import { AiMark } from "../AiMark";
import { openExplore } from "../exploreAddress";
import {
  byId,
  countWords,
  isCount,
  noteName,
  sayLink,
  type Graph,
  type CountLink,
  type GraphLink,
  type GraphNote,
  type NoteLink,
  type Picked,
} from "./model";
import { linkedSentence } from "../linkedSentence";
import { openNote } from "../noteAddress";

function NotePanel({ note }: { note: GraphNote }) {
  return (
    <>
      <h2>{noteName(note)}</h2>
      <p className="graph-quiet">{note.type ?? "No type"}</p>
      <button
        type="button"
        className="graph-tool"
        onClick={() => {
          openNote(note.id);
        }}
      >
        Open note
      </button>
      {note.steps > 0 && (
        <button
          type="button"
          className="graph-tool"
          onClick={() => {
            openExplore(note.id);
          }}
        >
          Explore from here
        </button>
      )}
    </>
  );
}

function Source({
  link,
  notes,
}: {
  link: NoteLink;
  notes: Map<string, GraphNote>;
}) {
  const { passageId, passageText } = link;
  if (passageId === null || !passageText) {
    return (
      <p className="graph-quiet">
        {passageId === null
          ? "It has no sentence: it was not made in the text."
          : "The paragraph it came from has been removed."}
      </p>
    );
  }
  // The words of the link are the name of the note it goes to.
  const sentence = linkedSentence(passageText, notes.get(link.to)?.name ?? "");
  return (
    <>
      <blockquote className="graph-quote">
        “{sentence.before}
        {sentence.link && <mark>{sentence.link}</mark>}
        {sentence.after}”
      </blockquote>
      <p className="graph-quiet">In {noteName(notes.get(link.from))}</p>
      <button
        type="button"
        className="graph-tool"
        onClick={() => {
          openNote(link.from, passageId);
        }}
      >
        Open the sentence
      </button>
    </>
  );
}

function LinkPanel({
  link,
  notes,
}: {
  link: NoteLink;
  notes: Map<string, GraphNote>;
}) {
  return (
    <>
      <h2>{sayLink(link, notes)}</h2>
      <p>
        {link.origin === "ai" ? (
          <>
            <AiMark /> AI made this link.
          </>
        ) : (
          "You made this link."
        )}
      </p>
      <Source link={link} notes={notes} />
    </>
  );
}

function CountPanel({
  link,
  notes,
}: {
  link: CountLink;
  notes: Map<string, GraphNote>;
}) {
  return (
    <>
      <h2>{sayLink(link, notes)}</h2>
      <p>{countWords(link)} between them.</p>
      <p className="graph-quiet">Open a group to see each link.</p>
    </>
  );
}

function AnyLinkPanel({
  link,
  notes,
}: {
  link: GraphLink;
  notes: Map<string, GraphNote>;
}) {
  return isCount(link) ? (
    <CountPanel link={link} notes={notes} />
  ) : (
    <LinkPanel link={link} notes={notes} />
  );
}

interface Props {
  graph: Graph;
  picked: Picked;
  onClose: () => void;
}

export function PickedPanel({ graph, picked, onClose }: Props) {
  const notes = byId(graph.notes);
  const note = picked.kind === "note" ? notes.get(picked.id) : undefined;
  const link = graph.links.find((one) => one.id === picked.id);
  return (
    <aside
      // A new choice takes the focus again.
      key={picked.id}
      className="graph-picked"
      aria-label="Selected"
      onKeyDown={(event) => {
        if (event.key === "Escape") {
          onClose();
        }
      }}
    >
      <button type="button" className="graph-tool" autoFocus onClick={onClose}>
        Close
      </button>
      {note && <NotePanel note={note} />}
      {picked.kind === "link" && link && (
        <AnyLinkPanel link={link} notes={notes} />
      )}
    </aside>
  );
}
