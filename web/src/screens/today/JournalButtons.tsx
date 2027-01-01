/** The journal's part of the header: "Saved", formatting and Details. */
interface Props {
  /** A day ahead has nothing to format. */
  ahead: boolean;
  toolbarOpen: boolean;
  onToggle: () => void;
  onStatusSlot: (element: HTMLDivElement | null) => void;
  onDetailsSlot: (element: HTMLDivElement | null) => void;
}

export function JournalButtons({
  ahead,
  toolbarOpen,
  onToggle,
  onStatusSlot,
  onDetailsSlot,
}: Props) {
  return (
    <>
      <div ref={onStatusSlot} className="day-status" />
      {!ahead && (
        <button
          type="button"
          className="note-tool"
          aria-label="Formatting"
          aria-pressed={toolbarOpen}
          onClick={onToggle}
        >
          Aa
        </button>
      )}
      <div ref={onDetailsSlot} className="contents" />
    </>
  );
}
