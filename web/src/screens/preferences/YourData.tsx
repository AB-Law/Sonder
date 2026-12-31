/** Take your writing with you, or delete the account. */
import { useState } from "react";

import { BUTTON } from "../../shared/controlStyles";
import { DeleteAccountDialog } from "./DeleteAccountDialog";

const DOWNLOADS = [
  { address: "/api/export/markdown", name: "Download as Markdown" },
  { address: "/api/export/json", name: "Download as JSON" },
];

export function YourData() {
  const [deleting, setDeleting] = useState(false);

  return (
    <section aria-labelledby="your-data" className="grid gap-4">
      <h2 id="your-data" className="font-writing text-2xl">
        Your data
      </h2>
      <p className="text-sm text-quiet">
        A zip of everything you have written, with your pictures. Markdown is
        for reading in other apps. JSON holds everything, and can be loaded into
        another Sonder. The file is not encrypted and includes your journal.
      </p>
      <div className="flex flex-wrap gap-2">
        {DOWNLOADS.map((download) => (
          <a
            key={download.address}
            href={download.address}
            download
            className={`${BUTTON} flex items-center`}
          >
            {download.name}
          </a>
        ))}
      </div>
      <button
        type="button"
        className={`${BUTTON} justify-self-start text-danger`}
        onClick={() => {
          setDeleting(true);
        }}
      >
        Delete account…
      </button>
      {deleting && (
        <DeleteAccountDialog
          onClose={() => {
            setDeleting(false);
          }}
        />
      )}
    </section>
  );
}
