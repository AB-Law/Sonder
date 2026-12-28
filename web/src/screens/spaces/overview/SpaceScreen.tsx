import { useCallback } from "react";

import { PrimaryButton } from "../../../shared/PrimaryButton";
import { SPACES_ADDRESS } from "../../../shared/spacesAddress";
import { useDocumentTitle } from "../../../shared/useDocumentTitle";
import { useLoad, type Loaded } from "../../../shared/useLoad";
import { Blocks } from "./Blocks";
import { readOverview, type Overview } from "./overviewApi";

function titleOf(state: Loaded<Overview | "missing">): string {
  return state.kind === "ready" && state.value !== "missing"
    ? `${state.value.space.name} · Sonder`
    : "Space · Sonder";
}

interface Props {
  state: Loaded<Overview | "missing">;
  onRetry: () => void;
  onStored: (fresh: Overview) => void;
}

function Content({ state, onRetry, onStored }: Props) {
  if (state.kind === "loading") {
    return (
      <p role="status" className="text-quiet">
        Loading the space…
      </p>
    );
  }
  if (state.kind === "failed") {
    return (
      <div role="alert" className="grid justify-items-start gap-3">
        <h1 className="font-display text-[44px] leading-none">
          This space did not open
        </h1>
        <p>Sonder is not answering. Nothing you wrote is lost.</p>
        <PrimaryButton onClick={onRetry}>Try again</PrimaryButton>
      </div>
    );
  }
  if (state.value === "missing") {
    return (
      <div className="grid justify-items-start gap-3">
        <h1 className="font-display text-[44px] leading-none">
          There is no such space
        </h1>
        <a href={SPACES_ADDRESS} className="text-accent underline">
          See your spaces
        </a>
      </div>
    );
  }
  return <Blocks shown={state.value} onStored={onStored} />;
}

/** One space's overview, at /#spaces/<id>. */
export function SpaceScreen({ id }: { id: string }) {
  const load = useCallback(() => readOverview(id), [id]);
  const { state, retry, replace } = useLoad(load);
  useDocumentTitle(titleOf(state));

  return (
    <main className="arrive mx-auto grid w-full max-w-190 content-start gap-4 px-5 py-9">
      <Content state={state} onRetry={retry} onStored={replace} />
    </main>
  );
}
