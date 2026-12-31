import { Heading } from "./Heading";

interface Props {
  fileName: string;
  /** Null while the file is still being sent. */
  count: { done: number; total: number } | null;
}

export function Progress({ fileName, count }: Props) {
  return (
    <div className="grid gap-3">
      <Heading>Importing</Heading>
      <p className="wrap-anywhere text-quiet">{fileName}</p>
      <progress
        aria-label="Files read"
        className="h-2 w-full appearance-none overflow-hidden rounded bg-panel [&::-moz-progress-bar]:bg-accent [&::-webkit-progress-bar]:bg-panel [&::-webkit-progress-value]:bg-accent"
        {...(count && { max: count.total, value: count.done })}
      />
      <p role="status">
        {count
          ? `Read ${String(count.done)} of ${String(count.total)} files`
          : "Sending the file…"}
      </p>
      <p className="text-sm text-quiet">
        {count
          ? "You can go elsewhere in Sonder. This carries on, and the result will be here."
          : "Keep Sonder open while the file is sent."}
      </p>
    </div>
  );
}
