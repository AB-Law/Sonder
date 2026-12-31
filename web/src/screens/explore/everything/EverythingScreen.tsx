/**
 * The graph of everything (/#explore): loading, failed, empty or drawn, with
 * one group open at most.
 */
import { countOf } from "../../../shared/graph/filters";
import { GraphView } from "../../../shared/graph/GraphView";
import { LIBRARY_ADDRESS } from "../../../shared/libraryAddress";
import { PrimaryButton } from "../../../shared/PrimaryButton";
import { useDocumentTitle } from "../../../shared/useDocumentTitle";
import { findEverywhere, groupName, type Everything } from "./everythingApi";
import { EverythingPages } from "./EverythingPages";
import { useEverything, type Controls } from "./useEverything";
import "../explore.css";

function Heading({
  shown,
  controls,
}: {
  shown: Everything;
  controls: Controls;
}) {
  const group = shown.opened?.group;
  return (
    <div className="explore-top">
      <h1>{group ? groupName(group) : "Everything"}</h1>
      {group && (
        <button
          type="button"
          className="explore-tool"
          onClick={() => {
            controls.close(group.id);
          }}
        >
          Close group
        </button>
      )}
    </div>
  );
}

/** What to say when there is nothing to draw, or nothing is linked. */
function alone({ groups, opened, asked }: Everything): string {
  if (countOf(asked.filters) > 0) {
    return groups.total === 0 ? "Nothing here matches." : "";
  }
  const linked = groups.groups.some((group) => group.kind === "linked");
  return opened || linked
    ? ""
    : "Nothing is linked yet. Type @ in a note to link it to another.";
}

function Drawn({ shown, controls }: { shown: Everything; controls: Controls }) {
  const { asked, groups } = shown;
  return (
    <GraphView
      graph={shown.graph}
      typeNames={shown.typeNames}
      choices={shown.choices}
      filters={asked.filters}
      onFilters={controls.narrow}
      search={(words) => findEverywhere(words, asked.filters)}
      onPage={(_after, found) => {
        controls.reveal(
          found,
          groups.groups.map((group) => group.id),
        );
      }}
      onGroup={controls.open}
      heading={<Heading shown={shown} controls={controls} />}
      alone={alone(shown)}
      more={<EverythingPages shown={shown} controls={controls} />}
    />
  );
}

function Content() {
  const controls = useEverything();
  const { state, retry } = controls;

  if (state.kind === "loading") {
    return (
      <p role="status" className="explore-blank">
        Loading the graph…
      </p>
    );
  }
  if (state.kind === "failed") {
    return (
      <div role="alert" className="explore-blank">
        <h1>The graph did not open</h1>
        <p>Sonder is not answering. Nothing you wrote is lost.</p>
        <PrimaryButton onClick={retry}>Try again</PrimaryButton>
      </div>
    );
  }
  const { groups, asked } = state.value;
  if (groups.total === 0 && countOf(asked.filters) === 0) {
    return (
      <div className="explore-blank">
        <h1>Nothing to explore yet</h1>
        <p>
          Type @ in a note to link it to another. Linked notes show up here.
        </p>
        <a className="text-accent underline" href={LIBRARY_ADDRESS}>
          Go to the Library
        </a>
      </div>
    );
  }
  return <Drawn shown={state.value} controls={controls} />;
}

export function EverythingScreen() {
  useDocumentTitle("Explore · Sonder");
  return (
    <main className="explore">
      <header className="explore-head">
        <span className="explore-quiet">Explore</span>
      </header>
      <Content />
    </main>
  );
}
