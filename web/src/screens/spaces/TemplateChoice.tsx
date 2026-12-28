import { TEMPLATE_NAMES, TEMPLATES, type TemplateName } from "./templates";

interface Props {
  chosen: TemplateName;
  onChoose: (template: TemplateName) => void;
}

/** Which template a new space starts from. */
export function TemplateChoice({ chosen, onChoose }: Props) {
  return (
    <fieldset className="grid gap-1">
      <legend className="mb-1.5 text-sm text-quiet">Start from</legend>
      {TEMPLATE_NAMES.map((name) => (
        <label
          key={name}
          className="flex cursor-pointer items-start gap-3 py-2"
        >
          <input
            type="radio"
            name="template"
            className="mt-0.5 size-5 flex-none accent-accent"
            checked={chosen === name}
            aria-labelledby={`template-${name}`}
            aria-describedby={`template-${name}-holds`}
            onChange={() => {
              onChoose(name);
            }}
          />
          <span className="grid">
            <strong id={`template-${name}`} className="text-sm">
              {TEMPLATES[name].name}
            </strong>
            <small
              id={`template-${name}-holds`}
              className="text-[13px] text-quiet"
            >
              {TEMPLATES[name].holds}
            </small>
          </span>
        </label>
      ))}
    </fieldset>
  );
}
