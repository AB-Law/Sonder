# A year of notes

A made-up person's journal, ideas, story drafts and book notes: over 300 notes,
from one line to several hundred words. It is bigger and messier than
[the 40 sample notes](../notes), which stay as the quick check. Every name and
event is invented, apart from well-known books and authors. Never add real notes.

[loading.py](loading.py) reads it. See [scoring the bigger sets](../sets.md).

## The files

- [world.txt](world.txt): the fact sheet. One line for each person, place and
  idea, with other names that are just as right.
- [notes](notes): the notes, mostly a month to a file, with the long ones last.
- [searches.txt](searches.txt): words to search for and the note to find.

## Writing a note

```text
## m01-07 journal
Had a {coffee|coffee} with {~the others|team}, so no {sleep|sleep}.
> coffee causes sleep
~ m01-02
```

- `{words|id}` must be found. `{~words|id}` is fine to suggest, but missing it
  is no fault.
- A book or film title is marked as the work, an idea, not as its author.
- `> id kind id` is a link. Both ends must be marked in that note.
- `~ id` says the note is related to another.
- "She" and "he" are not marked.

## Rules for scoring

- **Kept aside.** Every third note is held back. Tune prompts on the others, and
  use these only to confirm a result.
- **The lists are not complete.** Related pairs, links and "fine" marks are the
  clear ones only. Until a run's extra suggestions have been reviewed, trust the
  share found more than the share that was right.
- Two people are called Dev on purpose. Merging them is a fault.

## Limits

It is in English, with a few family words. It was written by Claude, so it does
not stand in for how you really write.
