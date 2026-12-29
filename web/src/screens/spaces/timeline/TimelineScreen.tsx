import { useCallback, type ReactNode } from "react";

import { PrimaryButton } from "../../../shared/PrimaryButton";
import { SPACES_ADDRESS, spaceAddress } from "../../../shared/spacesAddress";
import { useDocumentTitle } from "../../../shared/useDocumentTitle";
import { useLoad, type Loaded } from "../../../shared/useLoad";
import { SpaceTabs } from "../SpaceTabs";
import { Events } from "./Events";
import { readTimeline, type Timeline } from "./timelineApi";

type State = Loaded<Timeline | "missing">;

function titleOf(state: State): string {
  return state.kind === "ready" && state.value !== "missing"
    ? `${state.value.space.name} timeline · Sonder`
    : "Timeline · Sonder";
}

function Away({
  title,
  to,
  link,
}: {
  title: ReactNode;
  to: string;
  link: string;
}) {
  return (
    <div className="grid justify-items-start gap-3">
      {title}
      <a href={to} className="text-accent underline">
        {link}
      </a>
    </div>
  );
}

function Shown({
  shown,
  onStored,
}: {
  shown: Timeline;
  onStored: (fresh: Timeline) => void;
}) {
  const { space } = shown;
  const on = space.switches.timeline === true;
  return (
    <>
      <p className="text-sm wrap-anywhere text-quiet">
        <a href={SPACES_ADDRESS} className="hover:text-accent">
          Spaces
        </a>{" "}
        / {space.name}
      </p>
      <h1 className="font-display text-[44px] leading-none wrap-anywhere">
        {space.name}
      </h1>
      {on ? (
        <>
          <SpaceTabs space={space} on="timeline" />
          <Events shown={shown} onStored={onStored} />
        </>
      ) : (
        <Away
          title={
            <p>
              The timeline is off for this space. Turn it on in Space settings.
              Its events are kept.
            </p>
          }
          to={spaceAddress(space.id)}
          link="Go to the space"
        />
      )}
    </>
  );
}

interface Props {
  state: State;
  onRetry: () => void;
  onStored: (fresh: Timeline) => void;
}

function Content({ state, onRetry, onStored }: Props) {
  if (state.kind === "loading") {
    return (
      <p role="status" className="text-quiet">
        Loading the timeline…
      </p>
    );
  }
  if (state.kind === "failed") {
    return (
      <div role="alert" className="grid justify-items-start gap-3">
        <h1 className="font-display text-[44px] leading-none">
          The timeline did not open
        </h1>
        <p>Sonder is not answering. Nothing you wrote is lost.</p>
        <PrimaryButton onClick={onRetry}>Try again</PrimaryButton>
      </div>
    );
  }
  if (state.value === "missing") {
    return (
      <Away
        title={
          <h1 className="font-display text-[44px] leading-none">
            There is no such space
          </h1>
        }
        to={SPACES_ADDRESS}
        link="See your spaces"
      />
    );
  }
  return <Shown shown={state.value} onStored={onStored} />;
}

/** One space's timeline, at /#spaces/<id>/timeline. */
export function TimelineScreen({ id }: { id: string }) {
  const load = useCallback(() => readTimeline(id), [id]);
  const { state, retry, replace } = useLoad(load);
  useDocumentTitle(titleOf(state));

  return (
    <main className="arrive mx-auto grid w-full max-w-190 content-start gap-4 px-5 py-9">
      <Content state={state} onRetry={retry} onStored={replace} />
    </main>
  );
}
