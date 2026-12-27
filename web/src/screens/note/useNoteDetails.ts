/** A note's type and values with the types there are, and changing them. */
import { useCallback, useState } from "react";

import type { NoteProperties, NoteType } from "../../api/client";
import { allTypes } from "../../shared/typeApi";
import { useLoad } from "../../shared/useLoad";
import { readProperties, saveType, saveValue, type Value } from "./detailsApi";

export interface Details {
  types: NoteType[];
  properties: NoteProperties;
}

export function useNoteDetails(noteId: string) {
  const load = useCallback(async (): Promise<Details | null> => {
    const [types, properties] = await Promise.all([
      allTypes(),
      readProperties(noteId),
    ]);
    return types && properties ? { types, properties } : null;
  }, [noteId]);
  const { state, retry, replace } = useLoad(load);
  const [message, setMessage] = useState({ words: "", failed: false });

  async function apply(sent: Promise<NoteProperties | null>) {
    setMessage({ words: "Saving…", failed: false });
    const properties = await sent;
    if (properties && state.kind === "ready") {
      replace({ types: state.value.types, properties });
      setMessage({ words: "Saved", failed: false });
      return true;
    }
    setMessage({ words: "That was not saved. Try again.", failed: true });
    return false;
  }

  return {
    state,
    retry,
    message,
    setType: (typeId: string | null) => apply(saveType(noteId, typeId)),
    setValue: (fieldId: string, value: Value) =>
      apply(saveValue(noteId, fieldId, value)),
  };
}
