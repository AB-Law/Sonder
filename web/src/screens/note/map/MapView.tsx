/** The map once it has been read: as boxes, or as a list. */
import { useLayoutEffect, useRef, useState } from "react";

import { AiMark } from "../../../shared/AiMark";
import { useMediaQuery } from "../../../shared/useMediaQuery";
import { AddLink } from "./AddLink";
import { Board } from "./Board";
import { HELP_ID } from "./Box";
import { boxesFor, MOST_BOXES, NARROW, WIDE } from "./layout";
import { LinkDetails } from "./LinkDetails";
import { LinkList } from "./LinkList";
import type { MapLink } from "./links";
import type { MapData } from "./mapApi";
import { useLinks, type LinkChanges } from "./useLinks";
import { usePicked } from "./usePicked";
import { usePlaces } from "./usePlaces";

interface Props {
  noteId: string;
  data: MapData;
  onLinks: (links: MapLink[]) => void;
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
  const drawn = boxesFor({ noteId, ...data, places, spread });
  return { words, say, changes, add, drawn, spread, move };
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

/** What the arrows and the dashed lines mean. */
function Key() {
  return (
    <p className="map-key">
      The arrow points the way the link reads. Solid line: a link you made.
      Dashed line marked <AiMark />: a link AI made.
    </p>
  );
}

interface GraphProps {
  map: ReturnType<typeof useMapState>;
  data: MapData;
  asList: boolean;
  onPick: (linkId: string, opener: HTMLElement) => void;
}

function Graph({ map, data, asList, onPick }: GraphProps) {
  const { links, name } = data;
  const { boxes, linked } = map.drawn;
  return (
    <div className="map-graph">
      {links.length === 0 && (
        <p className="map-empty">Nothing is linked to or from this note yet.</p>
      )}
      {asList ? (
        <LinkList links={links} noteName={name} onPick={onPick} />
      ) : (
        <Board
          boxes={boxes}
          links={links}
          noteName={name}
          spread={map.spread}
          onMove={map.move}
          onPick={onPick}
        />
      )}
      {!asList && linked > MOST_BOXES && (
        <p className="map-more">
          Showing {MOST_BOXES} of {linked} linked notes. The list shows them
          all.
        </p>
      )}
      {links.length > 0 && <Key />}
    </div>
  );
}

export function MapView(props: Props) {
  const { links, name } = props.data;
  const map = useMapState(props);
  const [asList, setAsList] = useState(false);
  const listButton = useRef<HTMLButtonElement>(null);
  const { picked, pick, close, drop } = usePicked(links, () => {
    listButton.current?.focus();
  });

  return (
    <>
      <div className="map-bar">
        <p id={HELP_ID}>Drag a box, or move it with the arrow keys.</p>
        <p role="status">{map.words}</p>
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
      <div className="map-body">
        {picked && (
          <LinkDetails
            key={picked.link.id}
            each={picked}
            noteName={name}
            changes={droppingOnRemove(map.changes, drop)}
            onClose={close}
          />
        )}
        <Graph map={map} data={props.data} asList={asList} onPick={pick} />
      </div>
    </>
  );
}
