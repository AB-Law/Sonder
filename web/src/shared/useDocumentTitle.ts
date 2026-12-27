import { useEffect } from "react";

/** Names the browser tab after the screen, as WCAG asks of every page. */
export function useDocumentTitle(title: string): void {
  useEffect(() => {
    document.title = title;
  }, [title]);
}
