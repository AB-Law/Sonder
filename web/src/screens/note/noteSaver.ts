/**
 * Saves a note shortly after typing stops. One save is sent at a time, and a
 * save with no answer is sent again exactly as it was before anything newer.
 * Each change is kept on this device first, until the server has it.
 */
import type { Content, SaveRequest, Unsent } from "../../shared/unsentStore";
import { contentOf, type Doc } from "./doc";
import { keepSafe, warnBeforeLeaving, type Keeper } from "./keeping";
import { sendSave } from "./noteApi";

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
  /** Whether everything not yet sent is also kept on this device. */
  kept: boolean;
}

export interface SavedNote {
  noteId: string;
  /** Null for a note that is not stored yet. */
  versionId: string | null;
  /** `words` says whether the stored text, `content`, has any. */
  onStored: OnStored;
  /** Where unsent text is kept. Without one it is only in the page. */
  keeper?: Keeper;
  /** What an earlier visit left unsent. */
  kept?: Unsent | undefined;
  maySend?: () => boolean;
}

export type OnStored = (words: boolean, content: Content) => void;

export class NoteSaver {
  private state: SaveState = {
    status: "untouched",
    conflict: false,
    kept: true,
  };
  private readonly listeners = new Set<() => void>();
  private baseId: string | null;
  private unsent: Content | null = null;
  private request: SaveRequest | null = null;
  /** Refused text, kept until the next change. */
  private held: Content | null = null;
  private inFlight: Promise<void> | null = null;
  private words = false;
  private stopped = false;
  private timer: number | undefined;
  private deadline: number | null = null;
  /** The editor on screen, if one is. */
  private watcher: OnStored | null = null;

  constructor(private readonly note: SavedNote) {
    this.baseId = note.versionId;
    const { kept } = note;
    if (kept) {
      this.baseId = kept.baseId;
      this.request = kept.request;
      this.unsent = kept.content;
      this.words = kept.words;
      this.state = {
        status: this.waiting() ? "saving" : "untouched",
        conflict: kept.conflict,
        kept: true,
      };
    }
  }

  readonly subscribe = (listener: () => void): (() => void) => {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  };

  readonly snapshot = (): SaveState => this.state;

  get versionId(): string | null {
    return this.baseId;
  }

  /** The newest text the server does not have, or null. */
  pendingContent(): Content | null {
    return this.unsent ?? this.request?.content ?? this.held;
  }

  /** Has text to send, or something the writer has not been told. */
  busy(): boolean {
    const untold = this.state.conflict && this.watcher === null;
    return this.pendingContent() !== null || untold;
  }

  /** Tells the editor on screen about each save, until it calls the result. */
  watch(watcher: OnStored): () => void {
    this.watcher = watcher;
    this.keep();
    return () => {
      this.watcher = null;
    };
  }

  changed(doc: Doc): void {
    // Opening a new note and writing nothing stores nothing.
    const stored = this.baseId !== null || this.request !== null;
    if (this.stopped || (!stored && doc.textContent === "")) {
      return;
    }
    this.unsent = contentOf(doc);
    this.held = null;
    this.words = doc.textContent.trim() !== "";
    this.keep();
    if (this.request !== null && this.inFlight === null) {
      this.show(this.state.status); // Waiting to send the earlier one again.
      return;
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
        this.unsent = contentOf(doc);
        this.show("saving");
      }
      this.flush();
    });
  }

  /** Sends what is waiting now, for when the writer is leaving. */
  readonly flush = (): void => {
    void this.send();
  };

  stop(): void {
    this.stopped = true;
    window.clearTimeout(this.timer);
    window.removeEventListener("beforeunload", warnBeforeLeaving);
  }

  /** For a deleted note: nothing more is sent, and nothing stays on the device. */
  discard(): void {
    this.stop();
    this.unsent = null;
    this.request = null;
    this.held = null;
    this.state = { ...this.state, conflict: false };
    this.note.keeper?.clear();
  }

  private keep(): void {
    const unsent = {
      noteId: this.note.noteId,
      baseId: this.baseId,
      request: this.request,
      content: this.unsent ?? this.held,
      words: this.words,
      conflict: this.state.conflict,
    };
    const untold = this.state.conflict && this.watcher === null;
    const kept = keepSafe(this.note.keeper, unsent, untold);
    this.state = { ...this.state, kept };
  }

  private wait(ms: number): void {
    window.clearTimeout(this.timer);
    if (this.stopped) {
      return;
    }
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
        content: this.unsent,
      };
      this.unsent = null;
      this.deadline = null;
      // Before it is sent, so that a resend after closing has the same ID.
      this.keep();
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
    if (this.note.maySend?.() === false) {
      this.show("signed-out");
      this.wait(RETRY_MS);
      return Promise.resolve();
    }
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
    this.watcher?.(this.words, request.content);
    this.keep();
    if (this.unsent === null) {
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
    this.held = this.unsent === null ? (this.request?.content ?? null) : null;
    this.request = null;
    this.keep();
    this.show("refused");
  }

  private show(status: SaveStatus): void {
    this.state = { ...this.state, status };
    this.listeners.forEach((listener) => {
      listener();
    });
  }
}
