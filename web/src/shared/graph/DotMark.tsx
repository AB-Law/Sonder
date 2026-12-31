/** The mark of a dot: its type's, or how many notes a group has. */
import type { GraphNote } from "./model";
import { TypeMark } from "./TypeMark";
import { NO_TYPE, type Mark } from "./typeMarks";
import "./found.css";

/** Letters that tell the kinds apart, as types' letters do. */
export const FOUND_LETTERS = { person: "Pe", place: "Pl", idea: "Id" };

export function DotMark({
  note,
  marks,
}: {
  note: GraphNote;
  marks: Map<string, Mark>;
}) {
  if (note.found) {
    return (
      <span className="type-mark found-mark" aria-hidden="true">
        {FOUND_LETTERS[note.found]}
      </span>
    );
  }
  if (!note.group) {
    return <TypeMark mark={marks.get(note.type ?? "") ?? NO_TYPE} />;
  }
  return (
    <span
      className={
        note.group.separate ? "group-mark group-mark-separate" : "group-mark"
      }
      aria-hidden="true"
    >
      {note.group.count}
    </span>
  );
}
