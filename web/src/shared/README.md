# Shared parts

What more than one screen uses.

| File or folder                             | What it is                      |
| ------------------------------------------ | ------------------------------- |
| [account](account)                         | Layout and fields of the forms  |
| [Notice.tsx](Notice.tsx)                   | A problem with the whole screen |
| [PrimaryButton.tsx](PrimaryButton.tsx)     | The gold button                 |
| [useDocumentTitle.ts](useDocumentTitle.ts) | Names the browser tab           |

## Rules

- A busy button uses `aria-disabled`, not `disabled`, so it keeps focus.
