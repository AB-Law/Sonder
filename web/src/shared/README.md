# Shared parts

What more than one screen uses.

Each file says what it is in its first comment. Do not list the files here.
[account](account) holds the layout and fields of the forms.

## Rules

- A busy button uses `aria-disabled`, not `disabled`, so it keeps focus.
- A dialog takes its opening and closing from `useModalDialog`. The browser's
  own "closed" news comes late, and can shut the next dialog.
