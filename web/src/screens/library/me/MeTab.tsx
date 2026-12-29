/**
 * The "Me" page (#library/me): connections between notes, each to keep or
 * reject. After docs/design/screens/me/me.html.
 */
import { openNewNote } from "../../../shared/noteAddress";
import { PrimaryButton } from "../../../shared/PrimaryButton";
import { Connections } from "./Connections";
import type { Me } from "./meApi";
import { Notices } from "./Notices";
import { useConnections } from "./useConnections";

const HEADING = "font-display text-[44px] leading-none";

function Empty() {
  return (
    <div className="grid justify-items-start gap-3">
      <h2 className="font-writing text-2xl">Nothing found yet</h2>
      <p>
        Connections appear here once you have written a few notes and AI has
        compared them. Nothing is needed from you.
      </p>
      <PrimaryButton onClick={openNewNote}>New note</PrimaryButton>
    </div>
  );
}

function Ready({
  me,
  page,
}: {
  me: Me;
  page: ReturnType<typeof useConnections>;
}) {
  // Rejecting the last one must leave its Undo on the page.
  const empty = me.connections.length === 0 && !me.waiting && !page.said;
  return (
    <>
      <Notices me={me} />
      {empty ? (
        <Empty />
      ) : (
        <Connections
          me={me}
          said={page.said}
          onAnswer={page.answer}
          onUndo={page.undo}
        />
      )}
      <p className="border-t border-line pt-4 text-sm text-quiet">
        Notes marked “No AI” and spaces kept as a separate world are left out.
      </p>
    </>
  );
}

export function MeTab() {
  const page = useConnections();
  const { state, retry } = page;

  if (state.kind === "failed") {
    return (
      <div role="alert" className="grid justify-items-start gap-3">
        <h1 className={HEADING}>Me did not open</h1>
        <p>Sonder is not answering. Your notes and answers are unchanged.</p>
        <PrimaryButton onClick={retry}>Try again</PrimaryButton>
      </div>
    );
  }
  return (
    <>
      <h1 className={HEADING}>Me</h1>
      <p className="text-quiet">
        Connections between things you wrote, which you may not have noticed. It
        never guesses how you feel or what you are like.
      </p>
      {state.kind === "loading" ? (
        <p role="status" className="text-quiet">
          Loading Me…
        </p>
      ) : (
        <Ready me={state.value} page={page} />
      )}
    </>
  );
}
