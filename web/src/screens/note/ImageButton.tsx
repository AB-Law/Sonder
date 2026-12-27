import { useRef } from "react";

import { Icon } from "./icons";
import { IMAGE_TYPES } from "./imageApi";

export function ImageButton({ onPick }: { onPick: (files: File[]) => void }) {
  const input = useRef<HTMLInputElement>(null);
  return (
    <>
      <button
        type="button"
        className="note-tool note-button"
        aria-label="Image"
        title="Image"
        onClick={() => input.current?.click()}
      >
        <Icon shape="picture" />
      </button>
      <input
        ref={input}
        type="file"
        aria-label="Picture to add"
        accept={IMAGE_TYPES.join(",")}
        multiple
        hidden
        onChange={(event) => {
          onPick(Array.from(event.target.files ?? []));
          // So that the same file can be picked again.
          event.target.value = "";
        }}
      />
    </>
  );
}
