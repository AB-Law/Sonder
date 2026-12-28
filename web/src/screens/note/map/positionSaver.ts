/**
 * Saves where boxes were put. One save at a time for each box, so an older
 * place never arrives after a newer one.
 */
import type { Place } from "../../../api/client";

type Send = (boxId: string, place: Place) => Promise<boolean>;

export class PositionSaver {
  private readonly waiting = new Map<string, Place>();
  private readonly sending = new Set<string>();

  constructor(
    private readonly send: Send,
    private readonly tell: (saved: boolean) => void,
  ) {}

  save(boxId: string, place: Place): void {
    this.waiting.set(boxId, place);
    if (!this.sending.has(boxId)) {
      void this.drain(boxId);
    }
  }

  private async drain(boxId: string): Promise<void> {
    this.sending.add(boxId);
    let place = this.waiting.get(boxId);
    while (place) {
      this.waiting.delete(boxId);
      this.tell(await this.send(boxId, place));
      place = this.waiting.get(boxId);
    }
    this.sending.delete(boxId);
  }
}
