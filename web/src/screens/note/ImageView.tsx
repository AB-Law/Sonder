import { NodeViewWrapper, type ReactNodeViewProps } from "@tiptap/react";
import { useState } from "react";

import { imageSource } from "./imageApi";

export function ImageView({
  node,
  editor,
  updateAttributes,
}: ReactNodeViewProps) {
  const [broken, setBroken] = useState(false);
  const imageId = String(node.attrs.imageId);
  const alt = String(node.attrs.alt);
  return (
    <NodeViewWrapper as="figure" className="note-image">
      {broken ? (
        <p className="note-image-missing">This picture could not be loaded.</p>
      ) : (
        <img
          src={imageSource(imageId)}
          alt={alt || "Picture without a description"}
          data-drag-handle=""
          onError={() => {
            setBroken(true);
          }}
        />
      )}
      <input
        type="text"
        aria-label="Picture description"
        placeholder="Describe this picture"
        value={alt}
        onChange={(event) => {
          updateAttributes({ alt: event.target.value });
        }}
        onKeyDown={(event) => {
          if (event.key === "Enter" || event.key === "Escape") {
            event.preventDefault();
            editor.commands.focus();
          }
        }}
      />
    </NodeViewWrapper>
  );
}
