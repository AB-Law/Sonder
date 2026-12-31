import {
  IMPORT_ADDRESS,
  LIBRARY_ADDRESS,
  ME_ADDRESS,
  TYPES_ADDRESS,
  type LibraryPlace,
} from "../../shared/libraryAddress";
import { openHome } from "../../shared/noteAddress";
import { useDocumentTitle } from "../../shared/useDocumentTitle";
import { ImportTab } from "./import/ImportTab";
import { MeTab } from "./me/MeTab";
import { NotesTab } from "./NotesTab";
import { BUTTON, CHOSEN } from "../../shared/controlStyles";
import { TypesTab } from "./TypesTab";

const TABS = [
  ["me", "Me", ME_ADDRESS],
  ["notes", "Notes", LIBRARY_ADDRESS],
  ["types", "Types", TYPES_ADDRESS],
  ["import", "Import", IMPORT_ADDRESS],
] as const;

function Tab({ place }: { place: LibraryPlace }) {
  if (place.tab === "me") {
    return <MeTab />;
  }
  if (place.tab === "import") {
    return <ImportTab />;
  }
  return place.tab === "types" ? (
    <TypesTab />
  ) : (
    <NotesTab chosen={place.chosen} />
  );
}

export function LibraryScreen({ place }: { place: LibraryPlace }) {
  useDocumentTitle("Library · Sonder");

  return (
    <main className="arrive mx-auto grid max-w-170 content-start gap-5 px-5 py-9">
      <button
        type="button"
        className="min-h-11 cursor-pointer justify-self-start text-accent underline"
        onClick={openHome}
      >
        Back to Sonder
      </button>
      <nav aria-label="Library" className="flex gap-1">
        {TABS.map(([tab, name, address]) => (
          <a
            key={tab}
            href={address}
            aria-current={place.tab === tab ? "page" : undefined}
            className={`${BUTTON} ${CHOSEN} flex items-center`}
          >
            {name}
          </a>
        ))}
      </nav>
      <Tab place={place} />
    </main>
  );
}
