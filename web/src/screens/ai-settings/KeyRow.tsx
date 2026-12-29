import { useRef, useState, type Ref } from "react";

import type { Company, SavedKey } from "../../api/client";
import { BUTTON } from "../../shared/controlStyles";
import { removeKey, testKey } from "./aiSettingsApi";
import { COMPANY_NAMES, COMPANY_TITLES, testWords } from "./aiWords";
import { KeyDialog } from "./KeyDialog";
import { NOTE, ROW, TROUBLE } from "./styles";
import type { Change } from "./useAiSettings";

interface Told {
  words: string;
  trouble: boolean;
}

/** What the last test of this row's key found. */
function useKeyTest(company: Company) {
  const [told, setTold] = useState<Told | null>(null);

  function forget() {
    setTold(null);
  }

  async function test(lastFour: string) {
    setTold({ words: "Testing…", trouble: false });
    const result = await testKey(company);
    const words = testWords(result, company, lastFour);
    setTold({ words, trouble: result !== "works" });
  }

  return { told, test, forget };
}

interface ButtonsProps {
  name: string;
  saved: SavedKey | undefined;
  addRef: Ref<HTMLButtonElement>;
  onTest: (lastFour: string) => void;
  onAdd: () => void;
  onRemove: () => void;
}

/** "Add key" and "Replace" are one button, so the keyboard stays on it. */
function KeyButtons(props: ButtonsProps) {
  const { name, saved, addRef, onTest, onAdd, onRemove } = props;

  return (
    <div className="flex flex-wrap gap-2">
      {saved && (
        <button
          key="test"
          type="button"
          className={BUTTON}
          aria-label={`Test the ${name} key`}
          onClick={() => {
            onTest(saved.last_four);
          }}
        >
          Test
        </button>
      )}
      <button
        key="add"
        ref={addRef}
        type="button"
        className={BUTTON}
        aria-label={saved ? `Replace the ${name} key` : `Add ${name} key`}
        onClick={onAdd}
      >
        {saved ? "Replace" : "Add key"}
      </button>
      {saved && (
        <button
          key="remove"
          type="button"
          className={BUTTON}
          aria-label={`Remove the ${name} key`}
          onClick={onRemove}
        >
          Remove
        </button>
      )}
    </div>
  );
}

interface Props {
  company: Company;
  saved: SavedKey | undefined;
  change: Change;
  onSaved: () => Promise<SavedKey | undefined>;
}

export function KeyRow({ company, saved, change, onSaved }: Props) {
  const [adding, setAdding] = useState(false);
  const { told, test, forget } = useKeyTest(company);
  const add = useRef<HTMLButtonElement>(null);
  const name = COMPANY_NAMES[company];

  async function stored() {
    forget();
    const key = await onSaved();
    if (key) {
      await test(key.last_four);
    }
  }

  async function remove() {
    const done = `${name} key removed. Jobs waiting for it are kept.`;
    if (await change(removeKey(company), done)) {
      forget();
      // The button pressed is gone, so the keyboard goes to the one that stays.
      add.current?.focus();
    }
  }

  return (
    <li className={ROW}>
      <div className="min-w-0 flex-1 basis-60">
        <p className="font-semibold">{COMPANY_TITLES[company]}</p>
        <p className={NOTE}>
          {saved ? `Key saved, ends in ${saved.last_four}` : "No key"}
        </p>
        {told && (
          <p role="status" className={told.trouble ? TROUBLE : NOTE}>
            {told.words}
          </p>
        )}
      </div>
      <KeyButtons
        name={name}
        saved={saved}
        addRef={add}
        onTest={(lastFour) => void test(lastFour)}
        onAdd={() => {
          setAdding(true);
        }}
        onRemove={() => void remove()}
      />
      {adding && (
        <KeyDialog
          company={company}
          onSaved={() => void stored()}
          onClose={() => {
            setAdding(false);
          }}
        />
      )}
    </li>
  );
}
