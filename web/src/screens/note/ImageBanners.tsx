import type { Adding } from "./addImages";

const PROBLEMS = {
  "not-a-picture":
    "That file was not added. A picture can be PNG, JPEG, GIF or WebP, up to 10 MB.",
  failed:
    "The picture was not added. Check that Sonder is running, then try again.",
};

export function ImageBanners({ busy, problem }: Adding) {
  return (
    <>
      <p aria-live="polite" className={busy ? "note-banner" : "sr-only"}>
        {busy ? "Adding picture…" : ""}
      </p>
      {problem !== null && (
        <p role="alert" className="note-banner">
          {PROBLEMS[problem]}
        </p>
      )}
    </>
  );
}
