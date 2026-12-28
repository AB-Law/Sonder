/** What the screen says about who may read a note, and what a choice sends. */
import type {
  NoteHome,
  PrivacyDetail,
  PrivacyLevel,
  PrivacySetting,
} from "../../api/client";

interface Choice {
  level: PrivacyLevel;
  name: string;
  meaning: string;
}

export const CHOICES: readonly Choice[] = [
  {
    level: "cloud_allowed",
    name: "Cloud AI allowed",
    meaning:
      "May be sent to a cloud AI company. AI on this computer reads it too.",
  },
  {
    level: "local_only",
    name: "Local AI only",
    meaning: "Only AI on this computer. Nothing leaves it.",
  },
  {
    level: "no_ai",
    name: "No AI",
    meaning: "No AI reads it, so it gets no suggestions.",
  },
];

export const LEVEL_NAMES: Record<PrivacyLevel, string> = {
  cloud_allowed: "Cloud AI allowed",
  local_only: "Local AI only",
  no_ai: "No AI",
};

export const CALLED: Record<NoteHome, string> = {
  note: "this note",
  journal: "this journal page",
  inbox: "this thought",
};

const USUAL_WHY: Record<NoteHome, string> = {
  note: "The usual rule for a note.",
  journal: "The usual rule for a journal page.",
  inbox:
    "The usual rule for an Inbox thought. Once sorted, it follows the rule for notes.",
};

export function why({ setting, place }: PrivacyDetail): string {
  if (setting === "default") {
    return USUAL_WHY[place];
  }
  if (setting === "cloud_allowed" && place !== "note") {
    return `You allowed it for ${place === "journal" ? "this page" : "this thought"}.`;
  }
  return "You chose this.";
}

export function heldBack(count: number): string {
  const subject =
    count === 1 ? "1 paragraph stays" : `${String(count)} paragraphs stay`;
  const links = count === 1 ? "it links" : "they link";
  return `${subject} on this computer, because ${links} to a private note.`;
}

/**
 * Choosing the usual level stores nothing, so the note follows the usual rule.
 * A thought keeps what was chosen: sorting it would otherwise open it to the
 * cloud again.
 */
export function settingFor(
  level: PrivacyLevel,
  place: NoteHome,
): PrivacySetting {
  const usual =
    (place === "note" && level === "cloud_allowed") ||
    (place === "journal" && level === "local_only");
  return usual ? "default" : level;
}
