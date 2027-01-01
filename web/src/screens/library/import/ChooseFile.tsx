/** Picking a zip, or dropping one, and saying who may read what is in it. */
import { useRef, type DragEvent } from "react";

import { Notice } from "../../../shared/Notice";
import { PrimaryButton } from "../../../shared/PrimaryButton";
import { BUTTON } from "../../../shared/controlStyles";
import { Heading } from "./Heading";
import { isPdf } from "./importApi";

const MEGABYTE = 1024 * 1024;

function sizeOf(bytes: number): string {
  return bytes < MEGABYTE
    ? `${String(Math.max(1, Math.round(bytes / 1024)))} KB`
    : `${String(Math.round(bytes / MEGABYTE))} MB`;
}

interface PickProps {
  file: File | null;
  onPick: (file: File) => void;
}

function Picked({
  file,
  onAnother,
}: Readonly<{ file: File; onAnother: () => void }>) {
  return (
    <>
      <div className="min-w-0 flex-1 basis-50 wrap-anywhere">
        <p className="font-semibold">{file.name}</p>
        <p className="text-sm text-quiet">
          {sizeOf(file.size)}
          {isPdf(file.name) &&
            " · becomes one note, and the file is kept with it"}
        </p>
      </div>
      <button type="button" className={BUTTON} onClick={onAnother}>
        Choose another
      </button>
    </>
  );
}

function Pick({ file, onPick }: PickProps) {
  const input = useRef<HTMLInputElement>(null);
  const open = () => input.current?.click();

  function drop(event: DragEvent) {
    event.preventDefault();
    const [dropped] = event.dataTransfer.files;
    if (dropped) {
      onPick(dropped);
    }
  }

  return (
    <div
      onDragOver={(event) => {
        event.preventDefault();
      }}
      onDrop={drop}
      className={
        file
          ? "flex flex-wrap items-center gap-x-4 gap-y-2 rounded-xl border border-line p-4"
          : "grid justify-items-center gap-2 rounded-xl border border-dashed border-control px-4 py-9 text-center"
      }
    >
      <input
        ref={input}
        type="file"
        accept=".zip,.pdf"
        hidden
        aria-label="File to import"
        onChange={(event) => {
          const [chosen] = event.target.files ?? [];
          // So that choosing the same file again is noticed.
          event.target.value = "";
          if (chosen) {
            onPick(chosen);
          }
        }}
      />
      {file ? (
        <Picked file={file} onAnother={open} />
      ) : (
        <>
          <PrimaryButton onClick={open}>Choose a file</PrimaryButton>
          <p className="text-sm text-quiet">
            A zip up to 500 MB, or a PDF up to 25 MB. You can also drop it here.
          </p>
        </>
      )}
    </div>
  );
}

function AllowCloud({
  checked,
  onChange,
}: {
  checked: boolean;
  onChange: (checked: boolean) => void;
}) {
  return (
    <label className="flex cursor-pointer items-start gap-3">
      <input
        type="checkbox"
        className="mt-1 size-5 flex-none accent-(--color-accent)"
        checked={checked}
        aria-describedby="cloud-meaning"
        aria-labelledby="cloud-name"
        onChange={(event) => {
          onChange(event.target.checked);
        }}
      />
      <span>
        <strong id="cloud-name" className="block">
          Let cloud AI read what I import
        </strong>
        <span id="cloud-meaning" className="block text-sm text-quiet">
          Left unticked, only AI on this computer reads it. Journal pages stay
          on this computer even if you tick this. You can change any note later
          in its Details.
        </span>
      </span>
    </label>
  );
}

interface Props {
  file: File | null;
  cloud: boolean;
  refusal: string | null;
  online: boolean;
  onPick: (file: File) => void;
  onAllow: (cloud: boolean) => void;
  onStart: () => void;
}

export function ChooseFile(props: Props) {
  const { file, cloud, refusal, online, onPick, onAllow, onStart } = props;
  return (
    <div className="grid gap-5">
      <Heading>Import</Heading>
      <p className="text-quiet">
        Bring in a zipped folder of Markdown files, or one PDF.
      </p>
      {!online && (
        <p role="status" className="rounded-[10px] bg-panel px-3.5 py-3">
          You are offline. Importing needs Sonder to be reachable.
        </p>
      )}
      {refusal && <Notice>{refusal}</Notice>}
      <Pick file={file} onPick={onPick} />
      <AllowCloud checked={cloud} onChange={onAllow} />
      {file && online && (
        <div className="justify-self-start">
          <PrimaryButton onClick={onStart}>Import</PrimaryButton>
        </div>
      )}
    </div>
  );
}
