import { useState } from "react";

import type { Space } from "../../api/client";
import { CONTROL } from "../../shared/controlStyles";
import { FormDialog } from "../../shared/FormDialog";
import { storableText } from "../../shared/storable";
import { createSpace } from "./spacesApi";
import { TemplateChoice } from "./TemplateChoice";
import { TEMPLATES, type TemplateName } from "./templates";

interface Props {
  onMade: (space: Space) => void;
  onClose: () => void;
}

function useNewSpace(onMade: (space: Space) => void) {
  // One ID for this form, so a second try cannot make a second space.
  const [id] = useState(() => crypto.randomUUID());
  const [template, setTemplate] = useState<TemplateName>("story");
  const [name, setName] = useState("");
  const [separate, setSeparate] = useState(TEMPLATES.story.keepsSeparate);

  function choose(chosen: TemplateName) {
    setTemplate(chosen);
    setSeparate(TEMPLATES[chosen].keepsSeparate);
  }

  async function save(): Promise<string> {
    const words = storableText(name).trim();
    if (!words) {
      return "Give it a name first.";
    }
    const body = { id, name: words, template, keep_separate: separate };
    const space = await createSpace(body);
    if (space === null) {
      return "The space could not be made. Try again.";
    }
    onMade(space);
    return "";
  }

  return { template, choose, name, setName, separate, setSeparate, save };
}

/** Asks what a new space starts from, and its name. */
export function NewSpaceDialog({ onMade, onClose }: Props) {
  const form = useNewSpace(onMade);

  return (
    <FormDialog
      title="New space"
      note={TEMPLATES[form.template].adds}
      action="Create space"
      onSave={form.save}
      onClose={onClose}
    >
      <TemplateChoice chosen={form.template} onChoose={form.choose} />
      <label className="grid gap-1.5 text-sm font-semibold">
        Name
        <input
          className={CONTROL}
          maxLength={100}
          value={form.name}
          onChange={(event) => {
            form.setName(event.target.value);
          }}
        />
      </label>
      <label className="flex cursor-pointer items-start gap-3">
        <input
          type="checkbox"
          role="switch"
          className="space-switch"
          checked={form.separate}
          aria-labelledby="keep-separate"
          aria-describedby="keep-separate-means"
          onChange={(event) => {
            form.setSeparate(event.target.checked);
          }}
        />
        <span className="grid">
          <strong id="keep-separate" className="text-sm">
            Keep separate
          </strong>
          <small id="keep-separate-means" className="text-[13px] text-quiet">
            Its names and facts never mix with your other notes.
          </small>
        </span>
      </label>
    </FormDialog>
  );
}
