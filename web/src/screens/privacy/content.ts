/**
 * The wording of the privacy page, as approved by whoever runs the server.
 * Change what it says only with their approval.
 */

export interface Line {
  /** Said first, in bold. */
  lead?: string;
  text: string;
}

export interface Section {
  title: string;
  /** Paragraphs before the list. */
  before?: readonly string[];
  list?: readonly Line[];
  /** Paragraphs after the list. */
  after?: readonly string[];
}

export const SECTIONS: readonly Section[] = [
  {
    title: "What is stored",
    list: [
      {
        text: "Your name, email, time zone and theme. Your password is stored only as a scrambled fingerprint (a hash), never as the password itself. Sonder does not send email.",
      },
      {
        text: "Everything you write: notes, journal pages, Inbox thoughts, pictures, spaces and earlier versions.",
      },
      {
        text: "What AI and you make from your writing: links, names, views, summaries of meaning, and your yes or no answers.",
      },
      {
        text: "Your AI key, if you add one. It is stored locked, but the server holds what unlocks it.",
      },
      {
        text: "A record of each AI request: the model, the time and the cost. It holds none of your text.",
      },
      {
        text: "Technical logs, such as your IP address, the time and the pages your browser asked for. Words you search for are not written to them.",
      },
    ],
    after: [
      "Questions you ask Sonder and its answers are not saved. They are held in memory for follow-up questions and are gone when the server restarts.",
    ],
  },
  {
    title: "What I do with it",
    before: [
      "I run this server for people I invite. I will not read your writing unless you ask me for help with a problem, or the law requires it. I do not sell it, share it for advertising or use it to train AI. There are no ads, analytics or tracking.",
    ],
  },
  {
    title: "Cloud AI",
    before: [
      "Nothing goes to a cloud AI until you add your own key from Anthropic or OpenAI. After that:",
    ],
    list: [
      {
        lead: "Ordinary notes are sent by default.",
        text: "Sonder reads them in the background to link them. You can set any note to “local only” or “no AI”.",
      },
      {
        lead: "Journal pages and Inbox thoughts are not sent",
        text: "unless you allow that one page or thought. Text linked to private writing is treated as private too.",
      },
      {
        text: "A question you type is sent if you choose the cloud model for it, together with the passages used to answer it.",
      },
    ],
    after: [
      "The AI company handles what it receives under its own terms, and bills you. Sonder stops at a monthly limit that you set.",
      "Search by meaning uses a model that runs on this server. Your text is not sent to a cloud company for it. This server has no model of its own for reading notes, so private writing is not read by a language model here.",
    ],
  },
  {
    title: "In your browser",
    before: [
      "One cookie keeps you signed in for up to 30 days. Text you write while the server cannot be reached is kept in your browser, not encrypted, until it is sent. Be careful on a shared computer.",
    ],
  },
  {
    title: "Deleting and taking your writing",
    list: [
      {
        text: "You can download your writing at any time, as Markdown or JSON.",
      },
      {
        text: "Deleting a note removes it, its earlier versions and what AI made from it. Text or pictures you copied into other notes stay there. There is no undo.",
      },
      {
        text: "A single journal page cannot be deleted yet. You can empty it, but its earlier versions stay until you delete your account.",
      },
      {
        text: "Deleting your account removes everything you stored, including your pictures and AI key.",
      },
      {
        text: "Deleted things stay in backups for up to 30 days, then are gone. Backups kept away from the server are encrypted. The server also keeps the last week’s backups itself, not encrypted.",
      },
      {
        text: "Deleting here does not remove what was already sent to an AI company.",
      },
    ],
  },
];

export const CHANGES =
  "If this page changes in a way that matters, you will be told in the app before it applies. If I close this service, you will get at least 30 days to download your writing.";
