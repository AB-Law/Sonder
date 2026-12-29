/** The "Your own model" form, and what its buttons do. */
import { useState } from "react";

import type { LocalStatus } from "../../api/client";
import { chooseLocalModel, findModels, testModel } from "./aiSettingsApi";
import { changed, choiceOf, formOf, type OwnModel } from "./ownModelForm";
import { testedWords } from "./ownModelWords";
import type { Change } from "./useAiSettings";

export function useOwnModel(local: LocalStatus, change: Change) {
  const [form, setForm] = useState(() => formOf(local));
  const [found, setFound] = useState<string[]>([]);
  const [said, setSaid] = useState("");

  function set(part: Partial<OwnModel>) {
    setSaid("");
    setForm((before) => changed(before, part));
  }

  async function find() {
    setSaid("Looking…");
    const models = await findModels(form.address, form.key);
    setFound(models ?? []);
    setSaid(
      models ? `Found ${String(models.length)}.` : "No list from that address.",
    );
  }

  async function test() {
    setSaid("Testing…");
    setSaid(testedWords(await testModel(choiceOf(form))));
  }

  async function save() {
    setSaid("");
    await change(chooseLocalModel(choiceOf(form)), "Your model is saved.");
  }

  return { form, set, found, said, find, test, save };
}
