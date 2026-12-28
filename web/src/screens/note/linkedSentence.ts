/** The sentence of a paragraph that holds a link, cut around the link's words. */

export interface Sentence {
  before: string;
  /** Empty if the words are not in the paragraph, as after a rename. */
  link: string;
  after: string;
}

const sentences = new Intl.Segmenter(undefined, { granularity: "sentence" });

export function linkedSentence(paragraph: string, name: string): Sentence {
  const at = name ? paragraph.indexOf(name) : -1;
  if (at < 0) {
    return { before: paragraph.trim(), link: "", after: "" };
  }
  const end = at + name.length;
  // A full stop inside the name must not cut it, so its words are stood in for.
  const masked =
    paragraph.slice(0, at) + "x".repeat(name.length) + paragraph.slice(end);
  let from = 0;
  let to = paragraph.length;
  for (const { index, segment } of sentences.segment(masked)) {
    if (index <= at && at < index + segment.length) {
      from = index;
      to = index + segment.length;
    }
  }
  return {
    before: paragraph.slice(from, at).trimStart(),
    link: name,
    after: paragraph.slice(end, to).trimEnd(),
  };
}
