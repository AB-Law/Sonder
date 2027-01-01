/** What leaves the computer, said right under the choice. */
import type { RunsOn } from "../../api/client";

export const WHERE_WORDS: Record<RunsOn, string> = {
  computer:
    "No company gets your notes, even if you have saved a cloud key. Everything is read on this computer.",
  cloud:
    "Journal and Inbox notes are not sent unless you allow a page. Your other notes are sent to the service below, which bills you.",
  own_server:
    "Journal and Inbox notes are not sent unless you allow a page. Your other notes are sent to your server.",
};
