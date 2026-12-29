# LitBank passages

The first 400 words or fewer of ten old novels, with people and places marked
by human readers. It tests story text and names that repeat.

## Credit

From [LitBank](https://github.com/dbamman/litbank) by David Bamman and others,
licensed [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The novels
are in the public domain. The annotations are changed: see below. This credit
and licence cover `world.txt` and `notes/`, not the rest of Sonder.

## What was changed

[build.py](build.py) takes the opening sentences, keeps people and places, and
puts punctuation back against the words. A name must be found. Someone or
somewhere never named in the passage is only fine to suggest. Pronouns and other
words for a named person are left out.

It marks no ideas and no links, so a suggested idea or link here is not a fault.

## Remaking it

```sh
git clone https://github.com/dbamman/litbank /tmp/litbank
cd server && uv run python -m evals.litbank.build /tmp/litbank
```

The files are read the same way as [the year of notes](../year/README.md).
