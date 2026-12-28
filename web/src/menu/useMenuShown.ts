/** Whether the side panel is shown. The choice is kept in this browser. */
import { useState } from "react";

const HIDDEN = "sonder:menu-hidden";

export function useMenuShown() {
  const [shown, setShown] = useState(
    () => window.localStorage.getItem(HIDDEN) === null,
  );

  function toggle() {
    if (shown) {
      window.localStorage.setItem(HIDDEN, "yes");
    } else {
      window.localStorage.removeItem(HIDDEN);
    }
    setShown(!shown);
  }

  return { shown, toggle };
}
