/** The notes to link, one of them chosen. The keys come from the box or text. */
import { ChoiceLabel } from "./ChoiceLabel";
import type { Choice } from "./linkChoices";

interface Props {
  /** The box or text points at the list and its rows by this. */
  id: string;
  choices: readonly Choice[];
  index: number;
  choose: (choice: Choice) => void;
  className?: string;
  hidden?: boolean;
}

export function ChoiceList(props: Props) {
  const { id, choices, index, choose, className, hidden } = props;
  return (
    <ul
      id={id}
      className={className}
      role="listbox"
      aria-label="Notes to link"
      hidden={hidden}
    >
      {choices.map((choice, at) => (
        // A false alarm: a row never has the focus. The box or text above handles
        // Enter and the arrows for it.
        <li // NOSONAR (typescript:S1082)
          key={choice.kind === "note" ? choice.target.noteId : choice.kind}
          id={`${id}-${String(at)}`}
          role="option"
          aria-selected={at === index}
          // Keeps the cursor where it is, ready to go on writing.
          onMouseDown={(event) => {
            event.preventDefault();
          }}
          onClick={() => {
            choose(choice);
          }}
        >
          <ChoiceLabel choice={choice} />
        </li>
      ))}
    </ul>
  );
}
