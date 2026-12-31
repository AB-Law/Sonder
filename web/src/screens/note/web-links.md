# Web links

Part of the [writing screen](README.md), and of the daily page's editor. A web
address in the text can be clicked.

## The files

- [webLink.ts](webLink.ts): which words are a link, and how one opens.
- [links.css](links.css): how it looks.
- The Markdown export keeps it:
  [markdown_links.py](../../../../server/sonder/library/markdown_links.py).

## Rules that must stay true

1. Only http and https addresses become links, whether typed, pasted or loaded.
2. Only the address is stored, as `{"type": "link", "attrs": {"href": …}}`.
3. Sonder never fetches the page.

## Decisions

- Typed words need `http://` or `https://`, as `notes.md` looks like an address.
- A click opens a new tab that cannot reach back into Sonder. To edit a link's
  words, click beside it or use the arrow keys.
- Alt and Enter open the link beside the cursor, as a link inside editable text
  cannot take the focus.

## Tests

[webLink.test.ts](webLink.test.ts) covers what becomes a link,
[web-links.spec.ts](../../../e2e/web-links.spec.ts) a reload and a new tab, and
[test_markdown_links.py](../../../../server/tests/library/test_markdown_links.py)
the export.
