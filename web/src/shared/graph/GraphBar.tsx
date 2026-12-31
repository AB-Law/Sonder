/** The row above a graph: search, filters, zoom and the List button. */
import { useState, type RefObject } from "react";

import {
  countOf,
  LINK_CHOICES,
  NO_FILTERS,
  type Choice,
  type Choices,
  type Filters,
} from "./filters";
import type { Zoom } from "./GraphBoard";
import "./graphBar.css";

interface Props {
  zoom: RefObject<Zoom | null>;
  asList: boolean;
  onList: () => void;
  filters: Filters;
  onFilters: (filters: Filters) => void;
  choices: Choices;
  /** Enter in the search box. */
  onFind: (words: string) => void;
  /** "Show what AI found". */
  showFound: boolean;
  onShowFound: (show: boolean) => void;
}

function Find({ onFind }: Pick<Props, "onFind">) {
  const [words, setWords] = useState("");
  return (
    <form
      role="search"
      className="graph-find"
      onSubmit={(event) => {
        event.preventDefault();
        onFind(words);
      }}
    >
      <input
        type="search"
        aria-label="Find in this graph"
        placeholder="Find in this graph"
        maxLength={200}
        value={words}
        onChange={(event) => {
          setWords(event.target.value);
          // Clearing the box also takes back what was said about it.
          if (event.target.value === "") {
            onFind("");
          }
        }}
      />
    </form>
  );
}

function Pick({
  label,
  all,
  value,
  choices,
  onChange,
}: {
  label: string;
  all: string;
  value: string;
  choices: Choice[];
  onChange: (value: string) => void;
}) {
  return (
    <label>
      {label}
      <select
        value={value}
        onChange={(event) => {
          onChange(event.target.value);
        }}
      >
        <option value="">{all}</option>
        {choices.map((choice) => (
          <option key={choice.value} value={choice.value}>
            {choice.label}
          </option>
        ))}
      </select>
    </label>
  );
}

type PanelProps = Pick<Props, "filters" | "onFilters" | "choices">;

function Panel({ filters, onFilters, choices }: PanelProps) {
  return (
    <div className="graph-filters" id="graph-filters">
      <Pick
        label="Type"
        all="All types"
        value={filters.type}
        choices={choices.types}
        onChange={(type) => {
          onFilters({ ...filters, type });
        }}
      />
      <Pick
        label="Tag"
        all="All tags"
        value={filters.tag}
        choices={choices.tags}
        onChange={(tag) => {
          onFilters({ ...filters, tag });
        }}
      />
      <Pick
        label="Links"
        all="All links"
        value={filters.by}
        choices={LINK_CHOICES}
        onChange={(value) => {
          const by = LINK_CHOICES.find((one) => one.value === value)?.value;
          onFilters({ ...filters, by: by ?? "" });
        }}
      />
      <button
        type="button"
        className="graph-tool"
        onClick={() => {
          onFilters(NO_FILTERS);
        }}
      >
        Clear
      </button>
    </div>
  );
}

function Views({ zoom, asList, onList }: Props) {
  const tools = [
    { words: "−", name: "Zoom out", run: () => zoom.current?.zoomOut() },
    { words: "+", name: "Zoom in", run: () => zoom.current?.zoomIn() },
    { words: "Fit", name: "Fit", run: () => zoom.current?.fit() },
  ];
  return (
    <div className="graph-views" role="group" aria-label="View">
      {tools.map((tool) => (
        <button
          key={tool.name}
          type="button"
          className="graph-tool"
          aria-label={tool.name}
          disabled={asList}
          onClick={tool.run}
        >
          {tool.words}
        </button>
      ))}
      <button
        type="button"
        className="graph-tool"
        aria-pressed={asList}
        onClick={onList}
      >
        List
      </button>
    </div>
  );
}

export function GraphBar(props: Props) {
  const narrowed = countOf(props.filters);
  const [open, setOpen] = useState(narrowed > 0);
  return (
    <>
      <div className="graph-bar">
        <Find onFind={props.onFind} />
        <button
          type="button"
          className="graph-tool"
          aria-expanded={open}
          aria-controls={open ? "graph-filters" : undefined}
          onClick={() => {
            setOpen(!open);
          }}
        >
          Filters{narrowed > 0 && ` (${String(narrowed)})`}
        </button>
        <label className="graph-found">
          <input
            type="checkbox"
            role="switch"
            checked={props.showFound}
            onChange={(event) => {
              props.onShowFound(event.target.checked);
            }}
          />
          Show what AI found
        </label>
        <Views {...props} />
      </div>
      {open && <Panel {...props} />}
    </>
  );
}
