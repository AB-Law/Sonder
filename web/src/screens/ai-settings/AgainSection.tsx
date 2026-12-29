import { REBUILD_ADDRESS } from "../../shared/rebuildAddress";
import { Section } from "./Section";
import { NOTE } from "./styles";

/** The way to reading everything again, which has a screen of its own. */
export function AgainSection() {
  return (
    <Section id="again-name" title="Read everything again">
      <p className={NOTE}>
        After choosing a better model. You compare the results before anything
        changes.
      </p>
      <a
        href={REBUILD_ADDRESS}
        className="flex min-h-11 items-center justify-self-start text-accent underline underline-offset-4"
      >
        See what it takes
      </a>
    </Section>
  );
}
