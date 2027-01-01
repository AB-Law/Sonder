# Reading Markdown

Turns one Markdown file into an editor note, for the import of a folder. It
reads text and nothing else: no database, no files, and nothing is fetched.

## Public functions

`read_markdown(markdown, picture)` in
[markdown_reading.py](markdown_reading.py) gives a `ReadNote`: the note, the
fields from the top of the file, and the links an export lists at the end.
`picture` gives the ID of the image kept for a path, and `note` the note another
file becomes. Both may give None.

## The files

- [markdown_blocks.py](markdown_blocks.py): headings, lists, tables and others.
- [markdown_words.py](markdown_words.py): marks, links and pictures in a line.
- [markdown_fields.py](markdown_fields.py): the YAML fields.
- [obsidian_syntax.py](obsidian_syntax.py): `[[wiki links]]` and `#tags`.
- [editor_nodes.py](editor_nodes.py): the parts of an editor note.

## Rules that must stay true

1. Words are never dropped. What the editor cannot show stays as words.
2. A note holds only what the editor can show, or it could not be opened.
3. YAML is read as plain data. Nothing in it runs.

## Decisions

| In the file | In the note |
| --- | --- |
| Code, in a line or a block | Its words: the editor has no code yet |
| Headings of level 4 to 6 | Level 3, the smallest there is |
| A line break inside a paragraph | A line break, as it looks in the file |
| A web address link | A link |
| A link to another file of the folder | A link to its note |
| `[[name]]` of a file of the folder | A link to its note |
| Any other link | Its words, then the address |
| A picture with no kept image | Its description and path |
| HTML, but `<u>`, `<mark>` and `<br>` | As typed |
| A field of your own, such as `mood:` | A line at the end |
| Nesting too deep to read | The whole file as plain words |

- A first table row is always a header: Markdown has no table without one.
- `## Links` at the end is taken out only if the file has an export's ID and
  every line is in the export's shape.
- Fields start on the line right after `---`. A blank line there makes it a rule.
- Fields with YAML aliases are not loaded, as a small file could grow huge.
- Two lists of one kind, one straight after the other, read back as one.

markdown-it-py and PyYAML are MIT licensed. mdit-py-plugins was not needed.

## Tests

[test_markdown_reading.py](../../tests/library/test_markdown_reading.py) covers
IMP-1 and IMP-2.
