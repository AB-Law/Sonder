# Import

Part of [Screen designs](../../README.md). **Waiting for approval.** Design for
issue #317; the screen is built in #321, and PDF in #324.

## Open it

Run `python3 -m http.server 47315` in `docs/design`, open
<http://127.0.0.1:47315> and choose "Import". "Choose a file" and "Import" move
through the steps.

## Pictures

| State | Computer | Phone |
| --- | --- | --- |
| Choose a file | [Ink](pictures/import-choose-ink.png), [Paper](pictures/import-choose-paper.png) | [Ink](pictures/import-choose-phone-ink.png), [Paper](pictures/import-choose-phone-paper.png) |
| Zip chosen, box unticked | [Ink](pictures/import-ready-ink.png), [Paper](pictures/import-ready-paper.png) | [Ink](pictures/import-ready-phone-ink.png), [Paper](pictures/import-ready-phone-paper.png) |
| PDF chosen | [Ink](pictures/import-ready-pdf-ink.png), [Paper](pictures/import-ready-pdf-paper.png) | [Ink](pictures/import-ready-pdf-phone-ink.png), [Paper](pictures/import-ready-pdf-phone-paper.png) |
| Progress | [Ink](pictures/import-progress-ink.png), [Paper](pictures/import-progress-paper.png) | [Ink](pictures/import-progress-phone-ink.png), [Paper](pictures/import-progress-phone-paper.png) |
| Report with problems | [Ink](pictures/import-done-ink.png), [Paper](pictures/import-done-paper.png) | [Ink](pictures/import-done-phone-ink.png), [Paper](pictures/import-done-phone-paper.png) |
| Everything came in | [Ink](pictures/import-all-good-ink.png), [Paper](pictures/import-all-good-paper.png) | [Ink](pictures/import-all-good-phone-ink.png), [Paper](pictures/import-all-good-phone-paper.png) |
| Same file again | [Ink](pictures/import-nothing-new-ink.png), [Paper](pictures/import-nothing-new-paper.png) | [Ink](pictures/import-nothing-new-phone-ink.png), [Paper](pictures/import-nothing-new-phone-paper.png) |
| PDF came in | [Ink](pictures/import-pdf-done-ink.png), [Paper](pictures/import-pdf-done-paper.png) | [Ink](pictures/import-pdf-done-phone-ink.png), [Paper](pictures/import-pdf-done-phone-paper.png) |
| Scanned PDF | [Ink](pictures/import-pdf-scanned-ink.png), [Paper](pictures/import-pdf-scanned-paper.png) | [Ink](pictures/import-pdf-scanned-phone-ink.png), [Paper](pictures/import-pdf-scanned-phone-paper.png) |
| Wrong kind of file | [Ink](pictures/import-refused-ink.png), [Paper](pictures/import-refused-paper.png) | [Ink](pictures/import-refused-phone-ink.png), [Paper](pictures/import-refused-phone-paper.png) |
| Stopped part way | [Ink](pictures/import-failed-ink.png), [Paper](pictures/import-failed-paper.png) | [Ink](pictures/import-failed-phone-ink.png), [Paper](pictures/import-failed-phone-paper.png) |
| Offline | [Ink](pictures/import-offline-ink.png), [Paper](pictures/import-offline-paper.png) | [Ink](pictures/import-offline-phone-ink.png), [Paper](pictures/import-offline-phone-paper.png) |

## Decisions

- **Where:** a third tab in Library, after Types.
- **Cloud AI box:** unticked every time, never remembered. Unticked means
  imported notes are "Local AI only". Ticked means they follow the usual rule.
- **Journal pages:** always stay on this computer. The box does not open them.
- **Progress:** a count of files, not a guess at time. Leaving the screen does
  not stop the import, and the result stays on this screen. There is no Stop.
- **Report:** what failed is named, with the reason, above what is only missing
  a link or picture. Your own notes are never written over.
- **Same file again:** adds nothing and says so.
- **Size limits:** 500 MB for a zip and 25 MB for a PDF are proposals.
- **Scope:** #321 builds the zip. The PDF states wait for #324.

## What building this touches

- #319 must count progress and keep the last report, so the screen can ask for
  both after you come back.
- #319 also sets the zip limit, and must keep journal pages local.
- Missing links and pictures are reported once #320 is built.
