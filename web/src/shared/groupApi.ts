/** The calls for tags and collections, which the API treats alike. */
import {
  collectionsAddNote,
  collectionsAllGroups,
  collectionsCreate,
  collectionsOfNote,
  collectionsRemoveNote,
  tagsAddNote,
  tagsAllGroups,
  tagsCreate,
  tagsOfNote,
  tagsRemoveNote,
  type Group,
  type NewGroup,
} from "../api/client";

export type { Group };
export type GroupKind = "tags" | "collections";

interface Member {
  path: { group_id: string; note_id: string };
}

interface Calls {
  all: () => Promise<{ data?: Group[] | undefined }>;
  create: (body: NewGroup) => Promise<{ data?: Group | undefined }>;
  ofNote: (noteId: string) => Promise<{ data?: Group[] | undefined }>;
  add: (member: Member) => Promise<{ response?: Response | undefined }>;
  remove: (member: Member) => Promise<{ response?: Response | undefined }>;
}

const CALLS: Record<GroupKind, Calls> = {
  tags: {
    all: () => tagsAllGroups(),
    create: (body) => tagsCreate({ body }),
    ofNote: (noteId) => tagsOfNote({ path: { note_id: noteId } }),
    add: (member) => tagsAddNote(member),
    remove: (member) => tagsRemoveNote(member),
  },
  collections: {
    all: () => collectionsAllGroups(),
    create: (body) => collectionsCreate({ body }),
    ofNote: (noteId) => collectionsOfNote({ path: { note_id: noteId } }),
    add: (member) => collectionsAddNote(member),
    remove: (member) => collectionsRemoveNote(member),
  },
};

export async function allGroups(kind: GroupKind): Promise<Group[] | null> {
  return (await CALLS[kind].all()).data ?? null;
}

export async function groupsOfNote(
  kind: GroupKind,
  noteId: string,
): Promise<Group[] | null> {
  return (await CALLS[kind].ofNote(noteId)).data ?? null;
}

/** The group of this name, made if there is none. Names ignore capitals. */
export async function groupNamed(
  kind: GroupKind,
  name: string,
): Promise<Group | null> {
  const groups = await allGroups(kind);
  if (groups === null) {
    return null;
  }
  const same = groups.find(
    (group) => group.name.toLowerCase() === name.toLowerCase(),
  );
  if (same) {
    return same;
  }
  const body = { id: crypto.randomUUID(), name };
  return (await CALLS[kind].create(body)).data ?? null;
}

export async function setMember(
  kind: GroupKind,
  groupId: string,
  noteId: string,
  member: boolean,
): Promise<boolean> {
  const call = CALLS[kind][member ? "add" : "remove"];
  const { response } = await call({
    path: { group_id: groupId, note_id: noteId },
  });
  return response?.ok ?? false;
}
