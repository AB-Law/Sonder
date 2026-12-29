import type { LocalStatus } from "../../api/client";
import { BUTTON } from "../../shared/controlStyles";
import { PrimaryButton } from "../../shared/PrimaryButton";
import { KeyField, ServerFields, ThinkingField } from "./OwnModelFields";
import { needsTick, type OwnModel } from "./ownModelForm";
import { searchWords, STATES } from "./ownModelWords";
import { Section } from "./Section";
import { NOTE, ROWS } from "./styles";
import type { Change } from "./useAiSettings";
import { useOwnModel } from "./useOwnModel";

interface Props {
  local: LocalStatus;
  change: Change;
}

function Tick({ form, set }: { form: OwnModel; set: (on: boolean) => void }) {
  return (
    <label className="flex items-start gap-2 sm:ml-32">
      <input
        type="checkbox"
        className="mt-1 size-4"
        checked={form.confirmed}
        onChange={(event) => {
          set(event.target.checked);
        }}
      />
      <span>
        <span className="font-semibold">
          This model runs on my own computer.
        </span>
        <span className={`block ${NOTE}`}>
          Sonder can only check this for Ollama. In LM Studio, switch LM Link
          off, or it may run the model on another computer.
        </span>
      </span>
    </label>
  );
}

function State({ local }: { local: LocalStatus }) {
  const { title, told } = STATES[local.state];
  const trouble = local.state === "running" ? "" : "text-danger";
  return (
    <div className="min-w-0 flex-1 basis-60">
      <p className={`font-semibold ${trouble}`}>{title}</p>
      <p className={NOTE}>{told(local.model)}</p>
      <p className={NOTE}>{searchWords(local)}</p>
    </div>
  );
}

export function LocalSection({ local, change }: Props) {
  const { form, set, found, said, find, test, save } = useOwnModel(
    local,
    change,
  );

  return (
    <Section id="local-name" title="Your own model">
      <p className={NOTE}>
        A model you run yourself, for example with LM Studio or Ollama.
      </p>
      <form
        className={`${ROWS} grid gap-3 border-b py-3`}
        onSubmit={(event) => {
          event.preventDefault();
          void save();
        }}
      >
        <ServerFields
          form={form}
          set={set}
          found={found}
          onFind={() => void find()}
        />
        <KeyField form={form} set={set} saved={local.key_last_four} />
        <ThinkingField form={form} set={set} />
        {needsTick(local, form) && (
          <Tick
            form={form}
            set={(confirmed) => {
              set({ confirmed });
            }}
          />
        )}
        <div className="flex flex-wrap items-center gap-3">
          <State local={local} />
          <button type="button" className={BUTTON} onClick={() => void test()}>
            Test
          </button>
          <PrimaryButton>Save</PrimaryButton>
        </div>
        <p role="status" className={NOTE}>
          {said}
        </p>
      </form>
    </Section>
  );
}
