# Shared parts

What more than one screen uses.

| File or folder                             | What it is                             |
| ------------------------------------------ | -------------------------------------- |
| [account](account)                         | Layout and fields of the forms         |
| [Notice.tsx](Notice.tsx)                   | A problem with the whole screen        |
| [PrimaryButton.tsx](PrimaryButton.tsx)     | The gold button                        |
| [primaryStyle.ts](primaryStyle.ts)         | Its look, for links too                |
| [useMediaQuery.ts](useMediaQuery.ts)       | Screen size and motion settings        |
| [useDocumentTitle.ts](useDocumentTitle.ts) | Names the browser tab                  |
| [useLoad.ts](useLoad.ts)                   | Loading, failed or ready               |
| [noteAddress.ts](noteAddress.ts)           | The address of a note                  |
| [historyAddress.ts](historyAddress.ts)     | The address of a note's history        |
| [storedText.ts](storedText.ts)             | Showing a stored text, read only       |
| [conflictAddress.ts](conflictAddress.ts)   | The address of two versions            |
| [compare.ts](compare.ts)                   | How two texts differ                   |
| [blocks.ts](blocks.ts)                     | The blocks of a stored text            |
| [when.ts](when.ts)                         | "Today, 6:52 pm"                       |
| [useOnline.ts](useOnline.ts)               | Whether there is a connection          |
| [viewAddress.ts](viewAddress.ts)           | A note as Write, Split or Map          |
| [libraryAddress.ts](libraryAddress.ts)     | The addresses in the Library           |
| [searchAddress.ts](searchAddress.ts)       | Search's address and shortcut          |
| [inboxAddress.ts](inboxAddress.ts)         | The Inbox's address and new captures   |
| [spacesAddress.ts](spacesAddress.ts)       | The address of the list of spaces      |
| [FormDialog.tsx](FormDialog.tsx)           | A small form over the page             |
| [controlStyles.ts](controlStyles.ts)       | Looks of plain buttons and fields      |
| [groupApi.ts](groupApi.ts)                 | Tags and collections calls             |
| [typeApi.ts](typeApi.ts)                   | Lists the note types                   |
| [dayEditor.ts](dayEditor.ts)               | What the daily page asks of the editor |
| [pendingSaves.ts](pendingSaves.ts)         | Saves still on their way               |
| [unsentStore.ts](unsentStore.ts)           | Writing not yet sent, kept on disk     |
| [todayAddress.ts](todayAddress.ts)         | The daily page's address               |
| [editedWhen.ts](editedWhen.ts)             | A time as "3 weeks ago"                |
| [storable.ts](storable.ts)                 | Drops what the database cannot take    |

## Rules

- A busy button uses `aria-disabled`, not `disabled`, so it keeps focus.
