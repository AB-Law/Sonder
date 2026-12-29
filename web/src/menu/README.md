# The menu

The side panel on a computer and the bar on a phone, around every screen of
someone signed in, after the [design](../../../docs/design/shared/shell.js).

## The files

- [Shell.tsx](Shell.tsx): the menu around a screen, and the button that hides
  the panel.
- [SideMenu.tsx](SideMenu.tsx) and [PhoneBar.tsx](PhoneBar.tsx): the two shapes.
- [PlaceLink.tsx](PlaceLink.tsx) and [MenuIcon.tsx](MenuIcon.tsx): one item.
- [places.ts](places.ts): what is listed, and which item an address belongs to.
- [navigation.ts](navigation.ts): following an item without reloading.
- [useMenuShown.ts](useMenuShown.ts) and [useMore.ts](useMore.ts): what is open.
- [captureControl.ts](captureControl.ts): what Capture hands to the menu.

## Rules that must stay true

1. Only screens that exist are listed.
2. Item addresses start at `/`, so they work from a note or a day.

## Decisions

- Hidden, the panel leaves a narrow edge with its button, so the button never
  covers a page. The choice is kept in this browser.
- Below 721px the bar is shown, whatever was chosen for the panel. As in the
  design it holds Today, Inbox, Capture and Search, so Library and
  Spaces, and Review, are under "More".
- Signing out and "New note" stay on the start screen, reached by "Sonder" on a
  computer and "More" on a phone.

## Tests

[Shell.test.tsx](Shell.test.tsx), and [menu.spec.ts](../../e2e/menu.spec.ts)
for the keyboard and a phone.
