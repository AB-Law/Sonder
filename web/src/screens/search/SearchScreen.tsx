import { openHome } from "../../shared/noteAddress";
import { SEARCH_BOX_ID } from "../../shared/searchAddress";
import { useDocumentTitle } from "../../shared/useDocumentTitle";
import { counted } from "./counted";
import { FilterBar } from "./FilterBar";
import { MeaningOff, Outcome } from "./Outcome";
import { useSearch } from "./useSearch";

export function SearchScreen() {
  useDocumentTitle("Search · Sonder");
  const { asked, setAsked, state, retry, now } = useSearch();
  const typed = asked.words.trim() !== "";

  return (
    <main className="arrive mx-auto grid max-w-200 content-start gap-3 px-5 py-9">
      <button
        type="button"
        className="min-h-11 cursor-pointer justify-self-start text-accent underline"
        onClick={openHome}
      >
        Back to Sonder
      </button>
      <h1 className="sr-only">Search</h1>
      <form
        role="search"
        onSubmit={(event) => {
          event.preventDefault();
          now();
        }}
      >
        <input
          id={SEARCH_BOX_ID}
          type="search"
          aria-label="Words to find"
          placeholder="Words, or what it was about"
          autoComplete="off"
          autoFocus
          maxLength={200}
          value={asked.words}
          onChange={(event) => {
            setAsked({ ...asked, words: event.target.value });
          }}
          className="w-full rounded-[10px] border border-control bg-panel px-4 py-3 font-writing text-2xl"
        />
      </form>
      <FilterBar
        filters={asked.filters}
        onChange={(filters) => {
          setAsked({ ...asked, filters });
        }}
      />
      {typed && <MeaningOff state={state} />}
      <p role="status">{counted(typed, state)}</p>
      <Outcome typed={typed} state={state} onRetry={retry} />
    </main>
  );
}
