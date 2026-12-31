/**
 * One space's graph, at /#spaces/<id>/graph: loading, failed, not there, empty
 * or drawn.
 */
import { useCallback, type ReactNode } from "react";

import { countOf, type Filters } from "../../../shared/graph/filters";
import { GraphView } from "../../../shared/graph/GraphView";
import { useAsked } from "../../../shared/graph/useAsked";
import { PrimaryButton } from "../../../shared/PrimaryButton";
import { SPACES_ADDRESS, spaceAddress } from "../../../shared/spacesAddress";
import { useDocumentTitle } from "../../../shared/useDocumentTitle";
import { SpaceTabs } from "../SpaceTabs";
import { findInSpace, readSpaceGraph, type Mapped } from "./spaceGraphApi";
import "./spaceGraph.css";

function Head({ space }: { space: Mapped["space"] }) {
  return (
    <header className="space-graph-head">
      <p className="text-sm wrap-anywhere text-quiet">
        <a href={SPACES_ADDRESS} className="hover:text-accent">
          Spaces
        </a>{" "}
        / {space.name}
      </p>
      <h1 className="font-display text-[28px] wrap-anywhere">{space.name}</h1>
      <SpaceTabs space={space} on="graph" />
    </header>
  );
}

function Blank({ children }: { children: ReactNode }) {
  return <div className="space-graph-blank">{children}</div>;
}

interface PagesProps {
  shown: Mapped;
  filtered: boolean;
  after: number;
  onPage: (after: number) => void;
}

/** Shown once there is more than one page. */
function Pages({ shown, filtered, after, onPage }: PagesProps) {
  const { graph, total, next } = shown;
  if (next === null && after === 0) {
    return null;
  }
  return (
    <div className="graph-more">
      <p role="status">
        Showing {graph.notes.length} of {total} {filtered && "matching "}notes,
        the best linked first.
      </p>
      {after > 0 && (
        <button
          type="button"
          className="graph-tool"
          onClick={() => {
            onPage(0);
          }}
        >
          Back to the first
        </button>
      )}
      {next !== null && (
        <button
          type="button"
          className="graph-tool"
          onClick={() => {
            onPage(next);
          }}
        >
          Show the next ones
        </button>
      )}
    </div>
  );
}

function Failed({ onRetry }: { onRetry: () => void }) {
  return (
    <div role="alert" className="space-graph-blank">
      <h1>The graph did not open</h1>
      <p>Sonder is not answering. Nothing you wrote is lost.</p>
      <PrimaryButton onClick={onRetry}>Try again</PrimaryButton>
    </div>
  );
}

function Missing() {
  return (
    <Blank>
      <h1>There is no such space</h1>
      <a href={SPACES_ADDRESS} className="text-accent underline">
        See your spaces
      </a>
    </Blank>
  );
}

/** A space with no notes. */
function Empty({ space }: { space: Mapped["space"] }) {
  return (
    <>
      <Head space={space} />
      <Blank>
        <h2>Nothing to explore yet</h2>
        <p>Notes you put in this space show up here, with their links.</p>
        <a href={spaceAddress(space.id)} className="text-accent underline">
          Go to the overview
        </a>
      </Blank>
    </>
  );
}

type Asked = ReturnType<typeof useAsked<Mapped | "missing">>;

interface DrawnProps {
  shown: Mapped;
  /** What it was read with: newer filters may still be on their way. */
  answered: Filters;
  asked: Asked;
}

function Drawn({ shown, answered, asked }: DrawnProps) {
  const { after, filters, showPage, narrow } = asked;
  const filtered = countOf(answered) > 0;
  if (shown.total === 0 && !filtered) {
    return <Empty space={shown.space} />;
  }
  return (
    <GraphView
      graph={shown.graph}
      typeNames={shown.typeNames}
      choices={shown.choices}
      filters={filters}
      onFilters={narrow}
      search={(words) => findInSpace(shown.space.id, words, filters)}
      onPage={showPage}
      heading={<Head space={shown.space} />}
      alone={shown.total === 0 ? "Nothing here matches." : ""}
      more={
        <Pages
          shown={shown}
          filtered={filtered}
          after={after}
          onPage={showPage}
        />
      }
    />
  );
}

function titleOf(state: Asked["state"]): string {
  return state.kind === "ready" && state.value.value !== "missing"
    ? `${state.value.value.space.name} graph · Sonder`
    : "Graph · Sonder";
}

function Content({ id }: { id: string }) {
  const read = useCallback(
    (after: number, filters: Filters) => readSpaceGraph(id, after, filters),
    [id],
  );
  const asked = useAsked(read);
  const { state } = asked;
  useDocumentTitle(titleOf(state));

  if (state.kind === "loading") {
    return (
      <Blank>
        <p role="status">Loading the graph…</p>
      </Blank>
    );
  }
  if (state.kind === "failed") {
    return <Failed onRetry={asked.retry} />;
  }
  const { value, filters: answered } = state.value;
  return value === "missing" ? (
    <Missing />
  ) : (
    <Drawn shown={value} answered={answered} asked={asked} />
  );
}

export function SpaceGraphScreen({ id }: { id: string }) {
  return (
    <main className="space-graph">
      <Content id={id} />
    </main>
  );
}
