/**
 * Stands in for what the browser has and jsdom lacks. A test says which media
 * queries match, and when a watched element comes into view.
 */
import { afterEach } from "vitest";

export const matching = new Set<string>();

const watching = new Set<FakeObserver>();

class FakeObserver {
  constructor(
    private readonly tell: (entries: { isIntersecting: boolean }[]) => void,
  ) {}

  observe(): void {
    watching.add(this);
  }

  disconnect(): void {
    watching.delete(this);
  }

  show(): void {
    this.tell([{ isIntersecting: true }]);
  }
}

export function scrollIntoView(): void {
  for (const observer of watching) {
    observer.show();
  }
}

/** jsdom has the element but not its methods. */
function showModal(this: HTMLDialogElement): void {
  this.open = true;
}

function close(this: HTMLDialogElement): void {
  this.open = false;
  this.dispatchEvent(new Event("close"));
}

// Some tests run without a page, in Node alone.
if (typeof window !== "undefined") {
  // jsdom lays nothing out. The editor asks where text is before scrolling to it.
  const nowhere = () => [new DOMRect()];
  Object.assign(Range.prototype, {
    getClientRects: nowhere,
    getBoundingClientRect: () => new DOMRect(),
  });
  Object.assign(Text.prototype, { getClientRects: nowhere });
  Object.defineProperty(window, "IntersectionObserver", {
    configurable: true,
    writable: true,
    value: FakeObserver,
  });
  Object.assign(HTMLDialogElement.prototype, { showModal, close });
  Object.defineProperty(window, "matchMedia", {
    configurable: true,
    writable: true,
    value: (query: string) => ({
      matches: matching.has(query),
      addEventListener: () => undefined,
      removeEventListener: () => undefined,
    }),
  });
}

afterEach(async () => {
  matching.clear();
  if (typeof window !== "undefined") {
    // Unsent text and the savers holding it must not reach the next test.
    const { forgetSavers } = await import("../screens/note/savers");
    forgetSavers();
    window.localStorage.clear();
  }
});
