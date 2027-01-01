/** Reads the groups of everything, and the one group that is open. */
import {
  graphFindInClusters,
  graphGraphCluster,
  graphGraphClusters,
  type Cluster,
  type ClusterMatch,
  type Clusters,
  type OpenCluster,
} from "../../../api/client";
import { asQuery, type Filters } from "../../../shared/graph/filters";
import type { CountLink, Graph, GraphNote } from "../../../shared/graph/model";
import {
  linkOf,
  readMarking,
  type Marking,
} from "../../../shared/graph/reading";
import { savesDone } from "../../../shared/pendingSaves";

export interface Asked {
  filters: Filters;
  /** Where the page of groups starts. */
  after: number;
  /** The open group, and where its page of notes starts. */
  open: { id: string; after: number } | null;
  /** Set when a group was just opened or closed, to move to it. */
  move: { closed: string } | "opened" | null;
}

export interface Everything extends Marking {
  graph: Graph;
  groups: Clusters;
  /** Null when every group is closed. */
  opened: OpenCluster | null;
  asked: Asked;
}

export function groupName({ name, kind }: Cluster): string {
  if (kind === "unlinked") {
    return "Not linked yet";
  }
  return name === null || name === "" ? "Untitled" : name;
}

function groupDot(group: Cluster, steps: number): GraphNote {
  return {
    id: group.id,
    name: groupName(group),
    type: null,
    steps,
    group: { count: group.count, separate: group.kind === "separate" },
  };
}

function counted(
  from: string,
  to: string,
  { count, ai_only: aiOnly }: { count: number; ai_only: boolean },
): CountLink {
  return { id: `${from} ${to}`, from, to, count, aiOnly };
}

/** The open group's notes on the inside, the closed groups around them. */
function graphOf(groups: Clusters, opened: OpenCluster | null): Graph {
  const closed = groups.groups.filter((group) => group.id !== opened?.group.id);
  const drawn = new Set<string>(closed.map((group) => group.id));
  const between = groups.links
    .filter((l) => drawn.has(l.from_group_id) && drawn.has(l.to_group_id))
    .map((l) => counted(l.from_group_id, l.to_group_id, l));
  const notes = (opened?.notes ?? []).map((note) => ({
    id: note.id,
    name: note.name,
    type: note.type_name,
    steps: 1,
  }));
  const outward = (opened?.outward ?? [])
    .filter((l) => drawn.has(l.group_id))
    .map((l) => counted(l.note_id, l.group_id, l));
  return {
    notes: [
      ...notes,
      ...closed.map((group) => groupDot(group, opened ? 2 : 1)),
    ],
    links: [...(opened?.links ?? []).map(linkOf), ...outward, ...between],
  };
}

/** "closed" is a group that the filters, or a new link, have taken away. */
async function readGroup({
  open,
  filters,
}: Asked): Promise<OpenCluster | "closed" | null> {
  if (!open) {
    return "closed";
  }
  const read = await graphGraphCluster({
    path: { group_id: open.id },
    query: { after: open.after, ...asQuery(filters) },
  });
  if (read.response?.status === 404) {
    return "closed";
  }
  return read.data ?? null;
}

/** Says where to start after a group is opened or closed. */
function focused({ move }: Asked, graph: Graph): Graph {
  if (move === null) {
    return graph;
  }
  // An opened group's best note comes first.
  const focus = move === "opened" ? graph.notes[0]?.id : move.closed;
  return focus === undefined ? graph : { ...graph, focus };
}

export async function readEverything(asked: Asked): Promise<Everything | null> {
  // Twice: the links of what was just written are sent after its text is.
  await savesDone();
  await savesDone();
  const [groups, group, marking] = await Promise.all([
    graphGraphClusters({
      query: { after: asked.after, ...asQuery(asked.filters) },
    }),
    readGroup(asked),
    readMarking(),
  ]);
  if (!groups.data || group === null || !marking) {
    return null;
  }
  const opened = group === "closed" ? null : group;
  const graph = graphOf(groups.data, opened);
  return {
    ...marking,
    graph: focused(asked, graph),
    groups: groups.data,
    opened,
    asked,
  };
}

/**
 * The first note with this in its name, going through the groups. Null when
 * there is none, and "failed" when nothing answered.
 */
export async function findEverywhere(
  name: string,
  filters: Filters,
): Promise<ClusterMatch | null | "failed"> {
  const found = await graphFindInClusters({
    body: { name, ...asQuery(filters) },
  });
  return found.response?.ok ? (found.data ?? null) : "failed";
}
