/** The map once it has been read: as boxes, or as a list. */
import { useLayoutEffect, useRef, useState } from "react";

import type { OutgoingLink } from "../../../api/client";
import { AiMark } from "../../../shared/AiMark";
import { useMediaQuery } from "../../../shared/useMediaQuery";
import { AddLink } from "./AddLink";
import { Board } from "./Board";
import { HELP_ID } from "./Box";
import { boxesFor, NARROW, WIDE } from "./layout";
import { LinkRow, type LinkChanges } from "./LinkRow";
import type { MapData } from "./mapApi";
import { useLinks } from "./useLinks";
import { usePlaces } from "./usePlaces";

interface Props {
  noteId: string;
  data: MapData;
  onLinks: (links: OutgoingLink[]) => void;
}

function useMapState({ noteId, data, onLinks }: Props) {
  const [words, say] = useState("");
  const latest = useRef(data.links);
  useLayoutEffect(() => {
    latest.current = data.links;
  }, [data.links]);
  const { changes, add } = useLinks({
    noteId,
    current: () => latest.current,
    apply: (change) => {
      latest.current = change(latest.current);
      onLinks(latest.current);
    },
    say,
  });
  const { places, move } = usePlaces(noteId, data.positions, say);
  const spread = useMediaQuery("(max-width: 720px)") ? NARROW : WIDE;
  const boxes = boxesFor({ noteId, ...data, places, spread });
  return { words, say, changes, add, boxes, spread, move };
}

/** The link whose name was pressed on the board, shown above it. */
function usePicked(links: OutgoingLink[], fallback: () => void) {
  const [id, setId] = useState<string | null>(null);
  const opener = useRef<HTMLElement | null>(null);
  const picked = links.find((each) => each.link.id === id);
  return {
    picked,
    /** The removed link takes its buttons with it, so focus moves first. */
    drop: () => {
      setId(null);
      fallback();
    },
    pick: (linkId: string, from: HTMLElement) => {
      opener.current = from;
      setId(linkId);
    },
    close: () => {
      setId(null);
      if (opener.current?.isConnected) {
        opener.current.focus();
      } else {
        fallback();
      }
    },
  };
}

function droppingOnRemove(changes: LinkChanges, drop: () => void) {
  return {
    rename: changes.rename,
    remove: (linkId: string) => {
      drop();
      changes.remove(linkId);
    },
  };
}

interface PickedProps {
  outgoing: OutgoingLink;
  changes: LinkChanges;
  onClose: () => void;
}

function Picked({ outgoing, changes, onClose }: PickedProps) {
  return (
    <section
      className="map-picked"
      aria-label="Link"
      onKeyDown={(event) => {
        if (event.key === "Escape") {
          onClose();
        }
      }}
    >
      <LinkRow
        key={outgoing.link.id}
        outgoing={outgoing}
        changes={changes}
        autoFocus
      />
      <button type="button" className="map-tool" onClick={onClose}>
        Close
      </button>
    </section>
  );
}

/** What the dashed lines are, when there are any. */
function Key({ links }: { links: OutgoingLink[] }) {
  if (!links.some(({ link }) => link.origin === "ai")) {
    return null;
  }
  return (
    <p className="map-key">
      Solid line: a link you made. Dashed line marked <AiMark />: a link AI
      found. Select it to remove it.
    </p>
  );
}

export function MapView(props: Props) {
  const { links } = props.data;
  const map = useMapState(props);
  const { words, changes, boxes, spread, move } = map;
  const [asList, setAsList] = useState(false);
  const listButton = useRef<HTMLButtonElement>(null);
  const { picked, pick, close, drop } = usePicked(links, () => {
    listButton.current?.focus();
  });
  const rows = droppingOnRemove(changes, drop);

  return (
    <>
      <div className="map-bar">
        <p id={HELP_ID}>Drag a box, or move it with the arrow keys.</p>
        <p role="status">{words}</p>
        <button
          ref={listButton}
          type="button"
          className="map-tool"
          aria-pressed={asList}
          onClick={() => {
            setAsList(!asList);
          }}
        >
          List
        </button>
      </div>
      <AddLink noteId={props.noteId} onAdd={map.add} onFail={map.say} />
      {links.length === 0 && (
        <p className="map-empty">This note links to nothing yet.</p>
      )}
      {asList ? (
        <ul className="map-list" aria-label="Links">
          {links.map((outgoing) => (
            <li key={outgoing.link.id}>
              <LinkRow outgoing={outgoing} changes={rows} />
            </li>
          ))}
        </ul>
      ) : (
        <>
          {picked && (
            <Picked outgoing={picked} changes={rows} onClose={close} />
          )}
          <Board
            boxes={boxes}
            links={links}
            spread={spread}
            onMove={move}
            onPick={pick}
          />
          <Key links={links} />
        </>
      )}
    </>
  );
}
