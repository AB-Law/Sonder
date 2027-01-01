/** Sends the thoughts kept on this device once the server answers again. */
import { useEffect } from "react";

import { announceCaptured } from "../../shared/inboxAddress";
import { currentOwner } from "../../shared/unsentStore";
import { removeThought, thoughtsOf } from "../../shared/unsentThoughts";
import { sendThought } from "./captureApi";

/** The server can come back without the browser saying it is online. */
const AGAIN_MS = 30_000;

let sending = false;

async function sendKept(): Promise<void> {
  const owner = currentOwner();
  if (sending || owner === null) {
    return;
  }
  sending = true;
  try {
    for (const note of thoughtsOf(owner)) {
      if ((await sendThought(note)) !== "saved") {
        break;
      }
      removeThought(owner, note.note_id);
      announceCaptured();
    }
  } finally {
    sending = false;
  }
}

export function useKeptThoughts(): void {
  useEffect(() => {
    const send = () => {
      void sendKept();
    };
    send();
    const timer = window.setInterval(send, AGAIN_MS);
    window.addEventListener("online", send);
    return () => {
      window.clearInterval(timer);
      window.removeEventListener("online", send);
    };
  }, []);
}
