import type { MessageType } from "../../api/client";
import { BUTTON } from "../../shared/controlStyles";
import { LEVELS, OTHER, type OwnModel } from "./ownModelForm";
import { CHOICE, FIELD, HINT, NAME } from "./styles";

const LEVEL_NAMES: Record<string, string> = {
  off: "Off (recommended)",
  low: "Low",
  medium: "Medium",
  high: "High",
};

function asType(value: string): MessageType {
  return value === "anthropic" ? "anthropic" : "openai";
}

interface Props {
  form: OwnModel;
  set: (part: Partial<OwnModel>) => void;
}

function text(set: (value: string) => void) {
  return (event: { target: { value: string } }) => {
    set(event.target.value);
  };
}

interface AddressProps extends Props {
  found: string[];
  onFind: () => void;
}

export function ServerFields({ form, set, found, onFind }: AddressProps) {
  return (
    <>
      <div className={FIELD}>
        <label className={NAME} htmlFor="own-address">
          Server address
        </label>
        <input
          id="own-address"
          required
          className={CHOICE}
          value={form.address}
          onChange={text((address) => {
            set({ address });
          })}
        />
        <button type="button" className={BUTTON} onClick={onFind}>
          Find models
        </button>
      </div>
      <div className={FIELD}>
        <label className={NAME} htmlFor="own-model">
          Model name
        </label>
        <input
          id="own-model"
          required
          list="own-models"
          className={CHOICE}
          value={form.model}
          onChange={text((model) => {
            set({ model });
          })}
        />
        <datalist id="own-models">
          {found.map((model) => (
            <option key={model} value={model} />
          ))}
        </datalist>
        <p className={HINT}>Pick from the list, or type a name</p>
      </div>
    </>
  );
}

export function MessageTypeField({ form, set }: Props) {
  return (
    <label className={FIELD}>
      <span className={NAME}>Message type</span>
      <select
        className={CHOICE}
        value={form.messageType}
        onChange={text((messageType) => {
          set({ messageType: asType(messageType) });
        })}
      >
        <option value="openai">OpenAI style</option>
        <option value="anthropic">Anthropic style</option>
      </select>
    </label>
  );
}

export function KeyField({ form, set, saved }: Props & { saved: string }) {
  return (
    <label className={FIELD}>
      <span className={NAME}>Key</span>
      <input
        type="password"
        autoComplete="off"
        className={CHOICE}
        placeholder={
          saved ? `Saved, ends in ${saved}` : "Only if the server asks for one"
        }
        value={form.key}
        onChange={text((key) => {
          set({ key });
        })}
      />
    </label>
  );
}

export function ThinkingField({ form, set }: Props) {
  return (
    <div className={FIELD}>
      <label className={NAME} htmlFor="own-thinking">
        Thinking
      </label>
      <select
        id="own-thinking"
        className={CHOICE}
        value={form.thinking}
        onChange={text((thinking) => {
          set({ thinking });
        })}
      >
        {LEVELS.map((level) => (
          <option key={level} value={level}>
            {LEVEL_NAMES[level]}
          </option>
        ))}
        <option value={OTHER}>Other…</option>
      </select>
      {form.thinking === OTHER && (
        <input
          aria-label="Thinking word"
          required
          pattern="[A-Za-z0-9_\-]{1,32}"
          className={CHOICE}
          value={form.otherWord}
          onChange={text((otherWord) => {
            set({ otherWord });
          })}
        />
      )}
      <p className={HINT}>Longer thinking is slower and can get stuck</p>
    </div>
  );
}
