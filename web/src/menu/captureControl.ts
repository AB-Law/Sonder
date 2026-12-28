/** What a menu needs to offer quick capture. */
export interface CaptureControl {
  open: () => void;
  /** Whether the single C key opens it too. */
  letter: boolean;
}

export function captureKeys(letter: boolean): string {
  return letter ? "C Control+Shift+Space" : "Control+Shift+Space";
}
