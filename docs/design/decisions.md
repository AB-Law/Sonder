# Screen design decisions

Part of [Screen designs](README.md).

- **Menu:** a side panel with names. One button [hides it](screens/today/pictures/menu-hidden.png)
  and brings it back. On a phone it is a bar at the bottom. A top bar was
  rejected.
- **One account:** the front page offers "Create account" until one exists, then
  only "Sign in". Register then says the copy is taken.
- **Google sign-in later:** its button goes under the sign-in form, after "or".
  [The picture](screens/account/pictures/sign-in-google-later.png) shows the room
  kept for it. Leave it out of the app until it works.
- **Only what exists:** a menu item, or a feature on the front page, appears when
  its feature ships. Spaces and Explore join the menu later.
- **Home (#268):** see [its page](screens/home/README.md).
- **Daily page and calendar (#364):** formatting and details stay closed until
  asked for. Day, Week and Month switch at the top. The schedule is off until
  turned on. A day ahead takes entries, and its journal opens on the day.
- **Phone:** Write and Map, no Split. The toolbar sits above the keyboard.
- **Map:** everything also works from the keyboard, and as a list.
- **Graph (proposed, #238):** see [its page](screens/graph/README.md).
- **Capture:** opens over any screen. No title or type is asked for.
- **Inbox:** local AI only until sorted. Sorting keeps the words and their
  history. Deleting can be undone at once.
- **Search:** exact words, with type and date filters. It finds journal and Inbox
  text too, inside your own copy. It opens as a box over the screen (Ctrl K);
  the search screen is for all results and filters.
- **Import (proposed, #317):** see [its page](screens/library/import.md).
- **Types:** none are built in. Nothing offers to rename or delete a type or a
  field yet. Changing a note's type keeps its text.
- **Collections and labels:** removing one never removes a note.
- **Links:** `@` picks or creates a note. A link to a deleted note leaves the
  words, marked as removed. "Linked here" quotes the sentence.
- **History:** restoring adds a new version, so nothing is lost.
- **Two versions:** keep one. The other stays in history. A phone shows one at a
  time.
- **Who may read a note:** Details shows the level and why, with a Change
  button. Three choices; picking the usual one for that note means "follow the
  usual rule". A change is saved only with Save, so arrow keys cannot change it
  by accident. It replaces the dropdown drawn on the writing and daily pages.
- **Opening private text to the cloud:** any note a cloud AI cannot read now
  gets a warning first, one note at a time. "Keep it private" has the focus.
- **AI settings:** under Settings. One choice first, "On my computer" (the
  default) or "In the cloud", then only that choice's settings. Less used things
  sit below or under "Advanced". A hosted Sonder shows no choice. The older
  clickable page in [screens/ai](screens/ai/settings.html) shows the layout
  before this. A saved key shows only its last four characters.
- **AI mark:** anything AI made carries the word "AI", a diamond and a dashed
  edge or line, so colour is never the only sign. What you made has none.
- **Found in this note:** in Details, each item with its sentence; pressing the
  sentence marks it in the note. Links appear at once and can be removed. A
  person or idea becomes a note only on "Make a note". An unsure match asks
  first. Each answer can be undone, and a rejected item does not come back.
- **Related notes:** a reason and one sentence from each note. "Not related"
  removes the pair for good.
- **Search by meaning:** notes with your words come first, then "Close in
  meaning". With local AI off, search says so and shows words only.
- **Review:** in the menu after Spaces; on a phone, under More. One question at
  a time with both sources. A approves, R rejects, E edits, U undoes; the letters
  do nothing while you type. Skip puts a question at the end.
- **Merging:** AI always asks first. "Decided" lists your answers, to split apart
  or take back. You can also merge two yourself. Only things from the same world
  are offered. Contradictions stay on the note.
- **Read everything again:** under AI settings. Cost is shown first. Today's
  results stay in use until you choose; cancel changes nothing. Using the new
  results asks first and cannot be undone. Your answers carry over.
- **Fonts:** Instrument Serif for visitors, Newsreader for writing, Inter for
  buttons and labels.
- **Spaces:** proposed, see [screens/spaces](screens/spaces/README.md). Rows, not
  cards. In the menu after Library; on a phone, under More.
- **Status:** draft, canon or discarded, each with its own word and mark. Both
  status and timeline are switched on per space, in Space settings. Switching
  off hides them and keeps what was written.
- **Contradiction:** shown on the note with both quotes, as a possibility. It can
  be dismissed or the note made a draft, and either can be undone. Only canon
  notes are compared.
- **Timeline:** a list, earliest first. An event has a date, or sits before or
  after another in your own words. No date is made up. Ordering uses a form,
  never dragging, and a circle is refused. Events placed by another move with it.
- **Assistant (proposed, #262):** see [its page](screens/assistant/README.md).
- **Your views over time (proposed, #272):** see [its page](screens/views/README.md).
