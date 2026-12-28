/** Follows a pointer from where it was pressed until it lets go. */

interface Press {
  clientX: number;
  clientY: number;
  pointerId: number;
}

type Offset = (x: number, y: number, done: boolean) => void;

export function followPointer(press: Press, tell: Offset): void {
  const stop = new AbortController();
  let dragged = false;

  function report(event: PointerEvent, done: boolean): void {
    if (event.pointerId !== press.pointerId) {
      return;
    }
    const x = event.clientX - press.clientX;
    const y = event.clientY - press.clientY;
    dragged ||= x !== 0 || y !== 0;
    if (dragged) {
      tell(x, y, done);
    }
    if (done) {
      stop.abort();
    }
  }

  const options = { signal: stop.signal };
  window.addEventListener(
    "pointermove",
    (event) => {
      report(event, false);
    },
    options,
  );
  for (const end of ["pointerup", "pointercancel"] as const) {
    window.addEventListener(
      end,
      (event) => {
        report(event, true);
      },
      options,
    );
  }
}
