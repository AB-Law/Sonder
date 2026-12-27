# Shared parts

What more than one screen uses.

| File or folder                             | What it is                      |
| ------------------------------------------ | ------------------------------- |
| [account](account)                         | Layout and fields of the forms  |
| [Notice.tsx](Notice.tsx)                   | A problem with the whole screen |
| [PrimaryButton.tsx](PrimaryButton.tsx)     | The gold button                 |
| [primaryStyle.ts](primaryStyle.ts)         | Its look, for links too         |
| [useMediaQuery.ts](useMediaQuery.ts)       | Screen size and motion settings |
| [useDocumentTitle.ts](useDocumentTitle.ts) | Names the browser tab           |
| [useLoad.ts](useLoad.ts)                   | Loading, failed or ready        |
| [noteAddress.ts](noteAddress.ts)           | The address of a note           |
| [libraryAddress.ts](libraryAddress.ts)     | The addresses in the Library    |
| [searchAddress.ts](searchAddress.ts)       | Search's address and shortcut   |
| [groupApi.ts](groupApi.ts)                 | Tags and collections calls      |
| [typeApi.ts](typeApi.ts)                   | Lists the note types            |

## Rules

- A busy button uses `aria-disabled`, not `disabled`, so it keeps focus.
