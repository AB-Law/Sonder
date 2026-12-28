import type { ReactNode } from "react";

import type { CaptureControl } from "./captureControl";
import { MenuIcon } from "./MenuIcon";
import { useCurrentPlace } from "./navigation";
import { PhoneBar } from "./PhoneBar";
import { SideMenu } from "./SideMenu";
import { useMenuShown } from "./useMenuShown";
import "./menu.css";

const MENU_ID = "side-menu";

interface Props {
  capture: CaptureControl;
  children: ReactNode;
}

/** The menu around every screen of someone signed in. */
export function Shell({ capture, children }: Props) {
  const current = useCurrentPlace();
  const { shown, toggle } = useMenuShown();

  return (
    <div className="shell" data-menu={shown ? "shown" : "hidden"}>
      {/* Before the menu, so the keyboard reaches it first, shown or not. */}
      <button
        type="button"
        className="menu-toggle"
        aria-label="Menu"
        aria-expanded={shown}
        aria-controls={MENU_ID}
        title={shown ? "Hide the menu" : "Show the menu"}
        onClick={toggle}
      >
        <MenuIcon shape="menu" />
      </button>
      <SideMenu
        id={MENU_ID}
        shown={shown}
        current={current}
        capture={capture}
      />
      {children}
      <PhoneBar current={current} capture={capture} />
    </div>
  );
}
