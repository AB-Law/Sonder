// @ts-nocheck
// Made by `make client`. Do not edit.

import type { Client, ClientMeta, Options as Options2, RequestResult, TDataShape } from './client';
import { client } from './client.gen';
import type { AccountsCurrentData, AccountsCurrentErrors, AccountsCurrentResponses, AccountsRegisterData, AccountsRegisterErrors, AccountsRegisterResponses, AccountsRegistrationData, AccountsRegistrationErrors, AccountsRegistrationResponses, AccountsSignInData, AccountsSignInErrors, AccountsSignInResponses, AccountsSignOutData, AccountsSignOutErrors, AccountsSignOutResponses, CollectionsAddNoteData, CollectionsAddNoteErrors, CollectionsAddNoteResponses, CollectionsAllGroupsData, CollectionsAllGroupsErrors, CollectionsAllGroupsResponses, CollectionsCreateData, CollectionsCreateErrors, CollectionsCreateResponses, CollectionsNotesData, CollectionsNotesErrors, CollectionsNotesResponses, CollectionsOfNoteData, CollectionsOfNoteErrors, CollectionsOfNoteResponses, CollectionsRemoveData, CollectionsRemoveErrors, CollectionsRemoveNoteData, CollectionsRemoveNoteErrors, CollectionsRemoveNoteResponses, CollectionsRemoveResponses, DailyPagesOpenDayData, DailyPagesOpenDayErrors, DailyPagesOpenDayResponses, DailyPagesTodayData, DailyPagesTodayErrors, DailyPagesTodayResponses, HealthAliveData, HealthAliveErrors, HealthAliveResponses, HealthReadyData, HealthReadyErrors, HealthReadyResponses, ImagesAddData, ImagesAddErrors, ImagesAddResponses, ImagesReadData, ImagesReadErrors, ImagesReadResponses, LinksBacklinksData, LinksBacklinksErrors, LinksBacklinksResponses, LinksCreateData, LinksCreateErrors, LinksCreateResponses, LinksOutgoingData, LinksOutgoingErrors, LinksOutgoingResponses, LinksRemoveData, LinksRemoveErrors, LinksRemoveResponses, LinksRenameData, LinksRenameErrors, LinksRenameResponses, MapsPlaceData, MapsPlaceErrors, MapsPlaceResponses, MapsPositionsData, MapsPositionsErrors, MapsPositionsResponses, NotesCreateData, NotesCreateErrors, NotesCreateResponses, NotesListingData, NotesListingErrors, NotesListingResponses, NotesReadData, NotesReadErrors, NotesReadResponses, NotesReadVersionData, NotesReadVersionErrors, NotesReadVersionResponses, NotesSaveData, NotesSaveErrors, NotesSaveResponses, NoteTypesAddFieldData, NoteTypesAddFieldErrors, NoteTypesAddFieldResponses, NoteTypesAllTypesData, NoteTypesAllTypesErrors, NoteTypesAllTypesResponses, NoteTypesCreateData, NoteTypesCreateErrors, NoteTypesCreateResponses, NoteTypesPropertiesData, NoteTypesPropertiesErrors, NoteTypesPropertiesResponses, NoteTypesSetTypeData, NoteTypesSetTypeErrors, NoteTypesSetTypeResponses, NoteTypesSetValuesData, NoteTypesSetValuesErrors, NoteTypesSetValuesResponses, PreferencesChangeData, PreferencesChangeErrors, PreferencesChangeResponses, PreferencesCurrentData, PreferencesCurrentErrors, PreferencesCurrentResponses, SearchFindData, SearchFindErrors, SearchFindResponses, TagsAddNoteData, TagsAddNoteErrors, TagsAddNoteResponses, TagsAllGroupsData, TagsAllGroupsErrors, TagsAllGroupsResponses, TagsCreateData, TagsCreateErrors, TagsCreateResponses, TagsNotesData, TagsNotesErrors, TagsNotesResponses, TagsOfNoteData, TagsOfNoteErrors, TagsOfNoteResponses, TagsRemoveData, TagsRemoveErrors, TagsRemoveNoteData, TagsRemoveNoteErrors, TagsRemoveNoteResponses, TagsRemoveResponses } from './types.gen';

export type Options<TData extends TDataShape = TDataShape, ThrowOnError extends boolean = boolean, TResponse = unknown> = Options2<TData, ThrowOnError, TResponse> & {
    /**
     * You can provide a client instance returned by `createClient()` instead of
     * individual options. This might be also useful if you want to implement a
     * custom client.
     */
    client?: Client;
    /**
     * You can pass arbitrary values through the `meta` object. This can be
     * used to access values that aren't defined as part of the SDK function.
     */
    meta?: keyof ClientMeta extends never ? Record<string, unknown> : ClientMeta;
};

/**
 * Alive
 */
export const healthAlive = <ThrowOnError extends boolean = false>(options?: Options<HealthAliveData, ThrowOnError>): RequestResult<HealthAliveResponses, HealthAliveErrors, ThrowOnError> => (options?.client ?? client).get<HealthAliveResponses, HealthAliveErrors, ThrowOnError>({ url: '/health', ...options });

/**
 * Ready
 */
export const healthReady = <ThrowOnError extends boolean = false>(options?: Options<HealthReadyData, ThrowOnError>): RequestResult<HealthReadyResponses, HealthReadyErrors, ThrowOnError> => (options?.client ?? client).get<HealthReadyResponses, HealthReadyErrors, ThrowOnError>({ url: '/health/ready', ...options });

/**
 * Registration
 */
export const accountsRegistration = <ThrowOnError extends boolean = false>(options?: Options<AccountsRegistrationData, ThrowOnError>): RequestResult<AccountsRegistrationResponses, AccountsRegistrationErrors, ThrowOnError> => (options?.client ?? client).get<AccountsRegistrationResponses, AccountsRegistrationErrors, ThrowOnError>({ url: '/auth/registration', ...options });

/**
 * Register
 */
export const accountsRegister = <ThrowOnError extends boolean = false>(options: Options<AccountsRegisterData, ThrowOnError>): RequestResult<AccountsRegisterResponses, AccountsRegisterErrors, ThrowOnError> => (options.client ?? client).post<AccountsRegisterResponses, AccountsRegisterErrors, ThrowOnError>({
    url: '/auth/register',
    ...options,
    headers: {
        'Content-Type': 'application/json',
        ...options.headers
    }
});

/**
 * Sign In
 */
export const accountsSignIn = <ThrowOnError extends boolean = false>(options: Options<AccountsSignInData, ThrowOnError>): RequestResult<AccountsSignInResponses, AccountsSignInErrors, ThrowOnError> => (options.client ?? client).post<AccountsSignInResponses, AccountsSignInErrors, ThrowOnError>({
    url: '/auth/sign-in',
    ...options,
    headers: {
        'Content-Type': 'application/json',
        ...options.headers
    }
});

/**
 * Sign Out
 */
export const accountsSignOut = <ThrowOnError extends boolean = false>(options?: Options<AccountsSignOutData, ThrowOnError>): RequestResult<AccountsSignOutResponses, AccountsSignOutErrors, ThrowOnError> => (options?.client ?? client).post<AccountsSignOutResponses, AccountsSignOutErrors, ThrowOnError>({ url: '/auth/sign-out', ...options });

/**
 * Current
 */
export const accountsCurrent = <ThrowOnError extends boolean = false>(options?: Options<AccountsCurrentData, ThrowOnError>): RequestResult<AccountsCurrentResponses, AccountsCurrentErrors, ThrowOnError> => (options?.client ?? client).get<AccountsCurrentResponses, AccountsCurrentErrors, ThrowOnError>({ url: '/auth/me', ...options });

/**
 * Current
 */
export const preferencesCurrent = <ThrowOnError extends boolean = false>(options?: Options<PreferencesCurrentData, ThrowOnError>): RequestResult<PreferencesCurrentResponses, PreferencesCurrentErrors, ThrowOnError> => (options?.client ?? client).get<PreferencesCurrentResponses, PreferencesCurrentErrors, ThrowOnError>({ url: '/preferences', ...options });

/**
 * Change
 */
export const preferencesChange = <ThrowOnError extends boolean = false>(options: Options<PreferencesChangeData, ThrowOnError>): RequestResult<PreferencesChangeResponses, PreferencesChangeErrors, ThrowOnError> => (options.client ?? client).put<PreferencesChangeResponses, PreferencesChangeErrors, ThrowOnError>({
    url: '/preferences',
    ...options,
    headers: {
        'Content-Type': 'application/json',
        ...options.headers
    }
});

/**
 * Listing
 */
export const notesListing = <ThrowOnError extends boolean = false>(options?: Options<NotesListingData, ThrowOnError>): RequestResult<NotesListingResponses, NotesListingErrors, ThrowOnError> => (options?.client ?? client).get<NotesListingResponses, NotesListingErrors, ThrowOnError>({ url: '/notes', ...options });

/**
 * Create
 */
export const notesCreate = <ThrowOnError extends boolean = false>(options: Options<NotesCreateData, ThrowOnError>): RequestResult<NotesCreateResponses, NotesCreateErrors, ThrowOnError> => (options.client ?? client).post<NotesCreateResponses, NotesCreateErrors, ThrowOnError>({
    url: '/notes',
    ...options,
    headers: {
        'Content-Type': 'application/json',
        ...options.headers
    }
});

/**
 * Save
 */
export const notesSave = <ThrowOnError extends boolean = false>(options: Options<NotesSaveData, ThrowOnError>): RequestResult<NotesSaveResponses, NotesSaveErrors, ThrowOnError> => (options.client ?? client).post<NotesSaveResponses, NotesSaveErrors, ThrowOnError>({
    url: '/notes/{note_id}/versions',
    ...options,
    headers: {
        'Content-Type': 'application/json',
        ...options.headers
    }
});

/**
 * Read
 */
export const notesRead = <ThrowOnError extends boolean = false>(options: Options<NotesReadData, ThrowOnError>): RequestResult<NotesReadResponses, NotesReadErrors, ThrowOnError> => (options.client ?? client).get<NotesReadResponses, NotesReadErrors, ThrowOnError>({ url: '/notes/{note_id}', ...options });

/**
 * Read Version
 */
export const notesReadVersion = <ThrowOnError extends boolean = false>(options: Options<NotesReadVersionData, ThrowOnError>): RequestResult<NotesReadVersionResponses, NotesReadVersionErrors, ThrowOnError> => (options.client ?? client).get<NotesReadVersionResponses, NotesReadVersionErrors, ThrowOnError>({ url: '/notes/{note_id}/versions/{version_id}', ...options });

/**
 * All Types
 */
export const noteTypesAllTypes = <ThrowOnError extends boolean = false>(options?: Options<NoteTypesAllTypesData, ThrowOnError>): RequestResult<NoteTypesAllTypesResponses, NoteTypesAllTypesErrors, ThrowOnError> => (options?.client ?? client).get<NoteTypesAllTypesResponses, NoteTypesAllTypesErrors, ThrowOnError>({ url: '/note-types', ...options });

/**
 * Create
 */
export const noteTypesCreate = <ThrowOnError extends boolean = false>(options: Options<NoteTypesCreateData, ThrowOnError>): RequestResult<NoteTypesCreateResponses, NoteTypesCreateErrors, ThrowOnError> => (options.client ?? client).post<NoteTypesCreateResponses, NoteTypesCreateErrors, ThrowOnError>({
    url: '/note-types',
    ...options,
    headers: {
        'Content-Type': 'application/json',
        ...options.headers
    }
});

/**
 * Add Field
 */
export const noteTypesAddField = <ThrowOnError extends boolean = false>(options: Options<NoteTypesAddFieldData, ThrowOnError>): RequestResult<NoteTypesAddFieldResponses, NoteTypesAddFieldErrors, ThrowOnError> => (options.client ?? client).post<NoteTypesAddFieldResponses, NoteTypesAddFieldErrors, ThrowOnError>({
    url: '/note-types/{type_id}/fields',
    ...options,
    headers: {
        'Content-Type': 'application/json',
        ...options.headers
    }
});

/**
 * Properties
 */
export const noteTypesProperties = <ThrowOnError extends boolean = false>(options: Options<NoteTypesPropertiesData, ThrowOnError>): RequestResult<NoteTypesPropertiesResponses, NoteTypesPropertiesErrors, ThrowOnError> => (options.client ?? client).get<NoteTypesPropertiesResponses, NoteTypesPropertiesErrors, ThrowOnError>({ url: '/notes/{note_id}/properties', ...options });

/**
 * Set Values
 */
export const noteTypesSetValues = <ThrowOnError extends boolean = false>(options: Options<NoteTypesSetValuesData, ThrowOnError>): RequestResult<NoteTypesSetValuesResponses, NoteTypesSetValuesErrors, ThrowOnError> => (options.client ?? client).patch<NoteTypesSetValuesResponses, NoteTypesSetValuesErrors, ThrowOnError>({
    url: '/notes/{note_id}/properties',
    ...options,
    headers: {
        'Content-Type': 'application/json',
        ...options.headers
    }
});

/**
 * Set Type
 */
export const noteTypesSetType = <ThrowOnError extends boolean = false>(options: Options<NoteTypesSetTypeData, ThrowOnError>): RequestResult<NoteTypesSetTypeResponses, NoteTypesSetTypeErrors, ThrowOnError> => (options.client ?? client).put<NoteTypesSetTypeResponses, NoteTypesSetTypeErrors, ThrowOnError>({
    url: '/notes/{note_id}/type',
    ...options,
    headers: {
        'Content-Type': 'application/json',
        ...options.headers
    }
});

/**
 * Today
 */
export const dailyPagesToday = <ThrowOnError extends boolean = false>(options?: Options<DailyPagesTodayData, ThrowOnError>): RequestResult<DailyPagesTodayResponses, DailyPagesTodayErrors, ThrowOnError> => (options?.client ?? client).put<DailyPagesTodayResponses, DailyPagesTodayErrors, ThrowOnError>({ url: '/daily-pages/today', ...options });

/**
 * Open Day
 */
export const dailyPagesOpenDay = <ThrowOnError extends boolean = false>(options: Options<DailyPagesOpenDayData, ThrowOnError>): RequestResult<DailyPagesOpenDayResponses, DailyPagesOpenDayErrors, ThrowOnError> => (options.client ?? client).put<DailyPagesOpenDayResponses, DailyPagesOpenDayErrors, ThrowOnError>({ url: '/daily-pages/{day}', ...options });

/**
 * All Groups
 */
export const tagsAllGroups = <ThrowOnError extends boolean = false>(options?: Options<TagsAllGroupsData, ThrowOnError>): RequestResult<TagsAllGroupsResponses, TagsAllGroupsErrors, ThrowOnError> => (options?.client ?? client).get<TagsAllGroupsResponses, TagsAllGroupsErrors, ThrowOnError>({ url: '/tags', ...options });

/**
 * Create
 */
export const tagsCreate = <ThrowOnError extends boolean = false>(options: Options<TagsCreateData, ThrowOnError>): RequestResult<TagsCreateResponses, TagsCreateErrors, ThrowOnError> => (options.client ?? client).post<TagsCreateResponses, TagsCreateErrors, ThrowOnError>({
    url: '/tags',
    ...options,
    headers: {
        'Content-Type': 'application/json',
        ...options.headers
    }
});

/**
 * Remove
 */
export const tagsRemove = <ThrowOnError extends boolean = false>(options: Options<TagsRemoveData, ThrowOnError>): RequestResult<TagsRemoveResponses, TagsRemoveErrors, ThrowOnError> => (options.client ?? client).delete<TagsRemoveResponses, TagsRemoveErrors, ThrowOnError>({ url: '/tags/{group_id}', ...options });

/**
 * Notes
 */
export const tagsNotes = <ThrowOnError extends boolean = false>(options: Options<TagsNotesData, ThrowOnError>): RequestResult<TagsNotesResponses, TagsNotesErrors, ThrowOnError> => (options.client ?? client).get<TagsNotesResponses, TagsNotesErrors, ThrowOnError>({ url: '/tags/{group_id}/notes', ...options });

/**
 * Remove Note
 */
export const tagsRemoveNote = <ThrowOnError extends boolean = false>(options: Options<TagsRemoveNoteData, ThrowOnError>): RequestResult<TagsRemoveNoteResponses, TagsRemoveNoteErrors, ThrowOnError> => (options.client ?? client).delete<TagsRemoveNoteResponses, TagsRemoveNoteErrors, ThrowOnError>({ url: '/tags/{group_id}/notes/{note_id}', ...options });

/**
 * Add Note
 */
export const tagsAddNote = <ThrowOnError extends boolean = false>(options: Options<TagsAddNoteData, ThrowOnError>): RequestResult<TagsAddNoteResponses, TagsAddNoteErrors, ThrowOnError> => (options.client ?? client).put<TagsAddNoteResponses, TagsAddNoteErrors, ThrowOnError>({ url: '/tags/{group_id}/notes/{note_id}', ...options });

/**
 * Of Note
 */
export const tagsOfNote = <ThrowOnError extends boolean = false>(options: Options<TagsOfNoteData, ThrowOnError>): RequestResult<TagsOfNoteResponses, TagsOfNoteErrors, ThrowOnError> => (options.client ?? client).get<TagsOfNoteResponses, TagsOfNoteErrors, ThrowOnError>({ url: '/notes/{note_id}/tags', ...options });

/**
 * All Groups
 */
export const collectionsAllGroups = <ThrowOnError extends boolean = false>(options?: Options<CollectionsAllGroupsData, ThrowOnError>): RequestResult<CollectionsAllGroupsResponses, CollectionsAllGroupsErrors, ThrowOnError> => (options?.client ?? client).get<CollectionsAllGroupsResponses, CollectionsAllGroupsErrors, ThrowOnError>({ url: '/collections', ...options });

/**
 * Create
 */
export const collectionsCreate = <ThrowOnError extends boolean = false>(options: Options<CollectionsCreateData, ThrowOnError>): RequestResult<CollectionsCreateResponses, CollectionsCreateErrors, ThrowOnError> => (options.client ?? client).post<CollectionsCreateResponses, CollectionsCreateErrors, ThrowOnError>({
    url: '/collections',
    ...options,
    headers: {
        'Content-Type': 'application/json',
        ...options.headers
    }
});

/**
 * Remove
 */
export const collectionsRemove = <ThrowOnError extends boolean = false>(options: Options<CollectionsRemoveData, ThrowOnError>): RequestResult<CollectionsRemoveResponses, CollectionsRemoveErrors, ThrowOnError> => (options.client ?? client).delete<CollectionsRemoveResponses, CollectionsRemoveErrors, ThrowOnError>({ url: '/collections/{group_id}', ...options });

/**
 * Notes
 */
export const collectionsNotes = <ThrowOnError extends boolean = false>(options: Options<CollectionsNotesData, ThrowOnError>): RequestResult<CollectionsNotesResponses, CollectionsNotesErrors, ThrowOnError> => (options.client ?? client).get<CollectionsNotesResponses, CollectionsNotesErrors, ThrowOnError>({ url: '/collections/{group_id}/notes', ...options });

/**
 * Remove Note
 */
export const collectionsRemoveNote = <ThrowOnError extends boolean = false>(options: Options<CollectionsRemoveNoteData, ThrowOnError>): RequestResult<CollectionsRemoveNoteResponses, CollectionsRemoveNoteErrors, ThrowOnError> => (options.client ?? client).delete<CollectionsRemoveNoteResponses, CollectionsRemoveNoteErrors, ThrowOnError>({ url: '/collections/{group_id}/notes/{note_id}', ...options });

/**
 * Add Note
 */
export const collectionsAddNote = <ThrowOnError extends boolean = false>(options: Options<CollectionsAddNoteData, ThrowOnError>): RequestResult<CollectionsAddNoteResponses, CollectionsAddNoteErrors, ThrowOnError> => (options.client ?? client).put<CollectionsAddNoteResponses, CollectionsAddNoteErrors, ThrowOnError>({ url: '/collections/{group_id}/notes/{note_id}', ...options });

/**
 * Of Note
 */
export const collectionsOfNote = <ThrowOnError extends boolean = false>(options: Options<CollectionsOfNoteData, ThrowOnError>): RequestResult<CollectionsOfNoteResponses, CollectionsOfNoteErrors, ThrowOnError> => (options.client ?? client).get<CollectionsOfNoteResponses, CollectionsOfNoteErrors, ThrowOnError>({ url: '/notes/{note_id}/collections', ...options });

/**
 * Create
 */
export const linksCreate = <ThrowOnError extends boolean = false>(options: Options<LinksCreateData, ThrowOnError>): RequestResult<LinksCreateResponses, LinksCreateErrors, ThrowOnError> => (options.client ?? client).post<LinksCreateResponses, LinksCreateErrors, ThrowOnError>({
    url: '/links',
    ...options,
    headers: {
        'Content-Type': 'application/json',
        ...options.headers
    }
});

/**
 * Remove
 */
export const linksRemove = <ThrowOnError extends boolean = false>(options: Options<LinksRemoveData, ThrowOnError>): RequestResult<LinksRemoveResponses, LinksRemoveErrors, ThrowOnError> => (options.client ?? client).delete<LinksRemoveResponses, LinksRemoveErrors, ThrowOnError>({ url: '/links/{link_id}', ...options });

/**
 * Rename
 */
export const linksRename = <ThrowOnError extends boolean = false>(options: Options<LinksRenameData, ThrowOnError>): RequestResult<LinksRenameResponses, LinksRenameErrors, ThrowOnError> => (options.client ?? client).patch<LinksRenameResponses, LinksRenameErrors, ThrowOnError>({
    url: '/links/{link_id}',
    ...options,
    headers: {
        'Content-Type': 'application/json',
        ...options.headers
    }
});

/**
 * Outgoing
 */
export const linksOutgoing = <ThrowOnError extends boolean = false>(options: Options<LinksOutgoingData, ThrowOnError>): RequestResult<LinksOutgoingResponses, LinksOutgoingErrors, ThrowOnError> => (options.client ?? client).get<LinksOutgoingResponses, LinksOutgoingErrors, ThrowOnError>({ url: '/notes/{note_id}/links', ...options });

/**
 * Backlinks
 */
export const linksBacklinks = <ThrowOnError extends boolean = false>(options: Options<LinksBacklinksData, ThrowOnError>): RequestResult<LinksBacklinksResponses, LinksBacklinksErrors, ThrowOnError> => (options.client ?? client).get<LinksBacklinksResponses, LinksBacklinksErrors, ThrowOnError>({ url: '/notes/{note_id}/backlinks', ...options });

/**
 * Positions
 */
export const mapsPositions = <ThrowOnError extends boolean = false>(options: Options<MapsPositionsData, ThrowOnError>): RequestResult<MapsPositionsResponses, MapsPositionsErrors, ThrowOnError> => (options.client ?? client).get<MapsPositionsResponses, MapsPositionsErrors, ThrowOnError>({ url: '/notes/{note_id}/map', ...options });

/**
 * Place
 */
export const mapsPlace = <ThrowOnError extends boolean = false>(options: Options<MapsPlaceData, ThrowOnError>): RequestResult<MapsPlaceResponses, MapsPlaceErrors, ThrowOnError> => (options.client ?? client).put<MapsPlaceResponses, MapsPlaceErrors, ThrowOnError>({
    url: '/notes/{note_id}/map/{box_note_id}',
    ...options,
    headers: {
        'Content-Type': 'application/json',
        ...options.headers
    }
});

/**
 * Find
 */
export const searchFind = <ThrowOnError extends boolean = false>(options: Options<SearchFindData, ThrowOnError>): RequestResult<SearchFindResponses, SearchFindErrors, ThrowOnError> => (options.client ?? client).post<SearchFindResponses, SearchFindErrors, ThrowOnError>({
    url: '/search',
    ...options,
    headers: {
        'Content-Type': 'application/json',
        ...options.headers
    }
});

/**
 * Add
 */
export const imagesAdd = <ThrowOnError extends boolean = false>(options: Options<ImagesAddData, ThrowOnError>): RequestResult<ImagesAddResponses, ImagesAddErrors, ThrowOnError> => (options.client ?? client).put<ImagesAddResponses, ImagesAddErrors, ThrowOnError>({
    bodySerializer: null,
    url: '/notes/{note_id}/images/{image_id}',
    ...options,
    headers: {
        'Content-Type': 'application/octet-stream',
        ...options.headers
    }
});

/**
 * Read
 */
export const imagesRead = <ThrowOnError extends boolean = false>(options: Options<ImagesReadData, ThrowOnError>): RequestResult<ImagesReadResponses, ImagesReadErrors, ThrowOnError> => (options.client ?? client).get<ImagesReadResponses, ImagesReadErrors, ThrowOnError>({ url: '/images/{image_id}', ...options });
