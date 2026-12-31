/** The mark of a note's type, as letters in a shape. */
import type { Mark } from "./typeMarks";
import "./typeMark.css";

/** Hidden from screen readers: the type is always written out beside it. */
export function TypeMark({ mark }: { mark: Mark }) {
  return (
    <span aria-hidden="true" className={`type-mark type-mark-${mark.shape}`}>
      {mark.letters}
    </span>
  );
}
