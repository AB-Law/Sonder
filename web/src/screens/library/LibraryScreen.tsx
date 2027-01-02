import {
  BIN_ADDRESS,
  IMPORT_ADDRESS,
  LIBRARY_ADDRESS,
  ME_ADDRESS,
  TYPES_ADDRESS,
  type LibraryPlace,
} from "../../shared/libraryAddress";
import { WIDE_PAGE } from "../../shared/pageStyle";
import { useDocumentTitle } from "../../shared/useDocumentTitle";
import { BinTab } from "./bin/BinTab";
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
  ["bin", "Bin", BIN_ADDRESS],
] as const;

function Tab({ place }: { place: LibraryPlace }) {
  if (place.tab === "me") {
    return <MeTab />;
  }
  if (place.tab === "import") {
    return <ImportTab />;
  }
  if (place.tab === "bin") {
    return <BinTab />;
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
    <main className={`${WIDE_PAGE} relative`}>
      <nav
        aria-label="Library"
        className="flex flex-wrap gap-1 lg:absolute lg:top-9 lg:right-10"
      >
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
      {place.tab === "notes" ? (
        <Tab place={place} />
      ) : (
        // These read better as one column, so they keep to a narrower one.
        <div className="grid w-full max-w-170 content-start gap-5">
          <Tab place={place} />
        </div>
      )}
    </main>
  );
}
