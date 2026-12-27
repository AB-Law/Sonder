import type { ReactNode } from "react";

import { openHome, type NoteAddress } from "../../shared/noteAddress";
import { PrimaryButton } from "../../shared/PrimaryButton";
import { useDocumentTitle } from "../../shared/useDocumentTitle";
import { NoteEditor } from "./NoteEditor";
import { useNote } from "./useNote";
import "./note.css";

const PROBLEMS = {
  missing: ["There is no such note", "Nothing is stored at this address."],
  unsupported: [
    "This note cannot be shown here",
    "It has formatting this version of Sonder does not know. It was not changed.",
  ],
  failed: [
    "This note did not open",
    "Sonder is not answering. What you wrote before is safe where it was saved.",
  ],
} as const;

function Page({ children }: { children: ReactNode }) {
  return (
    <main className="note">
      <header className="note-head">
        <button type="button" className="note-tool" onClick={openHome}>
          ← Home
        </button>
      </header>
      <div className="note-column">{children}</div>
    </main>
  );
}

function Loading() {
  return (
    <div role="status" className="note-outline">
      <span className="sr-only">Loading the note</span>
      <span aria-hidden="true" />
      <span aria-hidden="true" />
      <span aria-hidden="true" />
    </div>
  );
}

export function NoteScreen({ address }: { address: NoteAddress }) {
  useDocumentTitle("Writing · Sonder");
  const { note, retry } = useNote(address);

  if (note.kind === "ready") {
    return (
      <NoteEditor
        noteId={address.id}
        content={note.content}
        versionId={note.versionId}
      />
    );
  }
  if (note.kind === "loading") {
    return (
      <Page>
        <Loading />
      </Page>
    );
  }
  const [title, words] = PROBLEMS[note.kind];
  return (
    <Page>
      <div role="alert" className="grid justify-items-start gap-4">
        <h1 className="font-writing text-4xl">{title}</h1>
        <p className="text-quiet">{words}</p>
        {note.kind === "failed" && (
          <PrimaryButton onClick={retry}>Try again</PrimaryButton>
        )}
      </div>
    </Page>
  );
}
