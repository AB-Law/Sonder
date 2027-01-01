/** The files a note was made from, such as an imported PDF. */
import { useCallback } from "react";

import { importFilesOfNote } from "../../api/client";
import { filePath } from "../../shared/filePath";
import { useLoad } from "../../shared/useLoad";

export function AttachedFiles({ noteId }: Readonly<{ noteId: string }>) {
  const { state, retry } = useLoad(
    useCallback(async () => {
      const { data } = await importFilesOfNote({ path: { note_id: noteId } });
      return data ?? null;
    }, [noteId]),
  );

  if (state.kind === "failed") {
    return (
      <div role="alert">
        <p>The note's files did not load.</p>
        <button type="button" className="note-tool" onClick={retry}>
          Try again
        </button>
      </div>
    );
  }
  // Most notes have none, so nothing is said until there is one.
  if (state.kind !== "ready" || state.value.length === 0) {
    return null;
  }
  return (
    <section aria-label="Files">
      <h3>Files</h3>
      <ul>
        {state.value.map((file) => (
          <li key={file.id}>
            <a href={filePath(file.id)} target="_blank" rel="noreferrer">
              {file.name}
            </a>
          </li>
        ))}
      </ul>
    </section>
  );
}
