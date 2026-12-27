interface Props {
  words: string | null;
}

/** A short word after the box has closed. */
export function CaptureNotice({ words }: Props) {
  return (
    // Always present, so that its words are read out when they appear.
    <p
      aria-live="polite"
      className="fixed bottom-36 left-1/2 z-20 -translate-x-1/2 whitespace-nowrap md:bottom-6"
    >
      {words && (
        <span className="block rounded-full border border-line bg-panel px-4 py-2 text-sm shadow-lg">
          {words}
        </span>
      )}
    </p>
  );
}
