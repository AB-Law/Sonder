/** Every link, those from this note apart from those to it. */
import { AiMark } from "../../../shared/AiMark";
import { phrase, type MapLink } from "./links";

interface Props {
  links: MapLink[];
  noteName: string;
  onPick: (linkId: string, opener: HTMLElement) => void;
}

function Group({ title, links, noteName, onPick }: Props & { title: string }) {
  if (links.length === 0) {
    return null;
  }
  return (
    <>
      <h2>{title}</h2>
      <ul aria-label={title}>
        {links.map((each) => (
          <li key={each.link.id}>
            {each.link.origin === "ai" && (
              <>
                <AiMark />{" "}
              </>
            )}
            <button
              type="button"
              onClick={(event) => {
                onPick(each.link.id, event.currentTarget);
              }}
            >
              {phrase(each, noteName)}
            </button>
            {each.link.origin !== "ai" && " · yours"}
          </li>
        ))}
      </ul>
    </>
  );
}

export function LinkList(props: Props) {
  return (
    <div className="map-list">
      <Group
        {...props}
        title="From this note"
        links={props.links.filter((each) => !each.incoming)}
      />
      <Group
        {...props}
        title="To this note"
        links={props.links.filter((each) => each.incoming)}
      />
    </div>
  );
}
