/**
 * Saves a note shortly after typing stops. One save is sent at a time, and a
 * save with no answer is sent again exactly as it was before anything newer.
 */
import { sendSave, type SaveRequest } from "./noteApi";

export const PAUSE_MS = 800;
/** Typing without a pause is still saved this often. */
export const LONGEST_WAIT_MS = 5000;
export const RETRY_MS = 3000;

export type SaveStatus =
  "untouched" | "saving" | "saved" | "offline" | "signed-out" | "refused";

/** A save that ended this way did not reach the app. */
const NOT_SENT = new Set<SaveStatus>(["offline", "signed-out", "refused"]);

export interface SaveState {
  status: SaveStatus;
  conflict: boolean;
}

/** The editor's document. It never changes, so it can be turned to JSON later. */
export interface Doc {
  textContent: string;
  toJSON: () => unknown;
}

export interface SavedNote {
  noteId: string;
  /** Null for a note that is not stored yet. */
  versionId: string | null;
  /** `words` says whether the stored text, `content`, has any. */
  onStored: (words: boolean, content: SaveRequest["content"]) => void;
}

export class NoteSaver {
  private state: SaveState = { status: "untouched", conflict: false };
  private readonly listeners = new Set<() => void>();
  private baseId: string | null;
  private unsent: Doc | null = null;
  private request: SaveRequest | null = null;
  private inFlight: Promise<void> | null = null;
  private words = false;
  private timer: number | undefined;
  private deadline: number | null = null;

  constructor(private readonly note: SavedNote) {
    this.baseId = note.versionId;
  }

  readonly subscribe = (listener: () => void): (() => void) => {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  };

  readonly snapshot = (): SaveState => this.state;

  changed(doc: Doc): void {
    // Opening a new note and writing nothing stores nothing.
    const stored = this.baseId !== null || this.request !== null;
    if (!stored && doc.textContent === "") {
      return;
    }
    this.unsent = doc;
    this.words = doc.textContent.trim() !== "";
    window.addEventListener("beforeunload", warnBeforeLeaving);
    if (this.request !== null && this.inFlight === null) {
      return; // Waiting to send the earlier one again.
    }
    this.show("saving");
    this.deadline ??= Date.now() + LONGEST_WAIT_MS;
    this.wait(Math.min(PAUSE_MS, this.deadline - Date.now()));
  }

  /**
   * Stores a note that is not stored yet, even an empty one, and says whether it
   * is stored.
   */
  storeNow(doc: Doc): Promise<boolean> {
    if (this.baseId !== null) {
      return Promise.resolve(true);
    }
    return new Promise((resolve) => {
      const stop = this.subscribe(() => {
        if (this.baseId !== null || NOT_SENT.has(this.state.status)) {
          stop();
          resolve(this.baseId !== null);
        }
      });
      if (this.request === null) {
        this.unsent = doc;
        this.show("saving");
      }
      this.flush();
    });
  }

  /** Sends what is waiting now, for when the writer is leaving. */
  readonly flush = (): void => {
    void this.send();
  };

  private wait(ms: number): void {
    window.clearTimeout(this.timer);
    this.timer = window.setTimeout(
      () => {
        this.timer = undefined;
        this.flush();
      },
      Math.max(ms, 0),
    );
  }

  private nextRequest(): SaveRequest | null {
    if (this.request === null && this.unsent !== null) {
      this.request = {
        noteId: this.note.noteId,
        versionId: crypto.randomUUID(),
        basedOnId: this.baseId,
        content: contentOf(this.unsent),
      };
      this.unsent = null;
      this.deadline = null;
    }
    return this.request;
  }

  /** Sends everything waiting. Ends early if a save is not accepted. */
  readonly finish = async (): Promise<void> => {
    do {
      await this.send();
    } while (this.state.status === "saving" && this.waiting());
  };

  private waiting(): boolean {
    return this.unsent !== null || this.request !== null;
  }

  private send(): Promise<void> {
    if (this.inFlight !== null) {
      return this.inFlight;
    }
    window.clearTimeout(this.timer);
    this.timer = undefined;
    const request = this.nextRequest();
    if (request === null) {
      return Promise.resolve();
    }
    this.inFlight = this.deliver(request);
    return this.inFlight;
  }

  private async deliver(request: SaveRequest): Promise<void> {
    const reply = await sendSave(request);
    this.inFlight = null;
    if (reply.kind === "saved") {
      this.stored(request, reply.conflict);
    } else if (reply.kind === "refused") {
      this.refused();
    } else {
      this.show(reply.kind);
      this.wait(RETRY_MS);
    }
  }

  private stored(request: SaveRequest, conflict: boolean): void {
    this.baseId = request.versionId;
    this.request = null;
    if (conflict) {
      this.state = { ...this.state, conflict };
    }
    this.note.onStored(this.words, request.content);
    if (this.unsent === null) {
      window.removeEventListener("beforeunload", warnBeforeLeaving);
      this.show("saved");
      return;
    }
    this.show("saving");
    // With no timer left, its pause ended while the last save was being sent.
    if (this.timer === undefined) {
      this.flush();
    }
  }

  /** Keeps the text, and tries it as a new save at the next change. */
  private refused(): void {
    this.request = null;
    this.show("refused");
  }

  private show(status: SaveStatus): void {
    this.state = { ...this.state, status };
    this.listeners.forEach((listener) => {
      listener();
    });
  }
}

function warnBeforeLeaving(event: BeforeUnloadEvent): void {
  event.preventDefault();
}

function contentOf(doc: Doc): SaveRequest["content"] {
  const json = doc.toJSON();
  return typeof json === "object" && json !== null ? { ...json } : {};
}
