// @ts-nocheck
// Made by `make client`. Do not edit.

export type ClientOptions = {
    baseUrl: `${string}://node_modules` | (string & {});
};

/**
 * Account
 *
 * What may be shown about the account. It has no password in any form.
 */
export type Account = {
    /**
     * Name
     */
    name: string;
    /**
     * Email
     */
    email: string;
};

/**
 * Backlink
 *
 * A link to a note, as that note sees it.
 */
export type Backlink = {
    link: Link;
    /**
     * Source Name
     */
    source_name: string;
    /**
     * Passage Text
     */
    passage_text: string | null;
};

/**
 * BoxPosition
 *
 * Where one note's box is on a map.
 */
export type BoxPosition = {
    /**
     * X
     */
    x: number;
    /**
     * Y
     */
    y: number;
    /**
     * Note Id
     */
    note_id: string;
};

/**
 * Credentials
 */
export type Credentials = {
    /**
     * Email
     */
    email: string;
};

/**
 * DailyPage
 *
 * The page of one day, as it reads now.
 */
export type DailyPage = {
    /**
     * Day
     */
    day: string;
    note: Note;
};

/**
 * Edit
 *
 * A new text for a note, and the version it was edited from.
 */
export type Edit = {
    /**
     * Version Id
     */
    version_id: string;
    /**
     * Based On Id
     */
    based_on_id: string;
    /**
     * Content
     */
    content: {
        [key: string]: JsonValue;
    };
};

/**
 * FieldDefinition
 */
export type FieldDefinition = {
    /**
     * Id
     */
    id: string;
    /**
     * Name
     */
    name: string;
    kind: FieldKind;
    /**
     * Choices
     */
    choices?: Array<string>;
};

/**
 * FieldKind
 */
export type FieldKind = 'text' | 'number' | 'date' | 'choice';

/**
 * Group
 *
 * A tag or a collection.
 */
export type Group = {
    /**
     * Id
     */
    id: string;
    /**
     * Name
     */
    name: string;
};

/**
 * GroupedNote
 *
 * A note in a group. Its name is empty if nothing is written.
 */
export type GroupedNote = {
    /**
     * Id
     */
    id: string;
    /**
     * Name
     */
    name: string;
};

/**
 * HTTPValidationError
 */
export type HttpValidationError = {
    /**
     * Detail
     */
    detail?: Array<ValidationError>;
};

/**
 * Health
 */
export type Health = {
    status: Status;
};

export type JsonValue = unknown;

/**
 * Link
 */
export type Link = {
    /**
     * Id
     */
    id: string;
    /**
     * From Note Id
     */
    from_note_id: string;
    /**
     * To Note Id
     */
    to_note_id: string;
    kind: LinkKind;
    /**
     * Passage Id
     */
    passage_id: string | null;
    origin: Origin;
    review_state: ReviewState;
    /**
     * Created At
     */
    created_at: string;
};

/**
 * LinkKind
 *
 * What the first note has to do with the second.
 */
export type LinkKind = 'relates_to' | 'causes' | 'part_of' | 'contradicts';

/**
 * ListOrder
 */
export type ListOrder = 'recent' | 'title';

/**
 * ListedNote
 */
export type ListedNote = {
    /**
     * Id
     */
    id: string;
    /**
     * Name
     */
    name: string;
    /**
     * Preview
     */
    preview: string;
    /**
     * Type Name
     */
    type_name: string | null;
    /**
     * Labels
     */
    labels: Array<string>;
    /**
     * Edited At
     */
    edited_at: string;
};

/**
 * Naming
 */
export type Naming = {
    kind: LinkKind;
};

/**
 * NewAccount
 */
export type NewAccount = {
    /**
     * Name
     */
    name: string;
    /**
     * Email
     */
    email: string;
};

/**
 * NewGroup
 */
export type NewGroup = {
    /**
     * Id
     */
    id: string;
    /**
     * Name
     */
    name: string;
};

/**
 * NewLink
 *
 * A link you make. The device chooses its ID.
 */
export type NewLink = {
    /**
     * Link Id
     */
    link_id: string;
    /**
     * From Note Id
     */
    from_note_id: string;
    /**
     * To Note Id
     */
    to_note_id: string;
    kind?: LinkKind;
    /**
     * Passage Id
     */
    passage_id?: string | null;
};

/**
 * NewNote
 */
export type NewNote = {
    /**
     * Note Id
     */
    note_id: string;
    /**
     * Version Id
     */
    version_id: string;
    /**
     * Content
     */
    content: {
        [key: string]: JsonValue;
    };
};

/**
 * NewNoteType
 */
export type NewNoteType = {
    /**
     * Type Id
     */
    type_id: string;
    /**
     * Name
     */
    name: string;
    /**
     * Fields
     */
    fields?: Array<FieldDefinition>;
};

/**
 * Note
 *
 * A note as it reads now.
 */
export type Note = {
    version: Version;
    /**
     * Paragraphs
     */
    paragraphs: Array<Paragraph>;
};

/**
 * NotePage
 */
export type NotePage = {
    /**
     * Notes
     */
    notes: Array<ListedNote>;
    /**
     * Next
     */
    next: string | null;
};

/**
 * NoteProperties
 *
 * A note's type, and the values of that type's fields.
 */
export type NoteProperties = {
    /**
     * Note Id
     */
    note_id: string;
    /**
     * Type Id
     */
    type_id: string | null;
    /**
     * Values
     */
    values: {
        [key: string]: string | number | number;
    };
};

/**
 * NoteType
 */
export type NoteType = {
    /**
     * Id
     */
    id: string;
    /**
     * Name
     */
    name: string;
    /**
     * Fields
     */
    fields: Array<FieldDefinition>;
};

/**
 * Origin
 */
export type Origin = 'you' | 'ai';

/**
 * OutgoingLink
 *
 * A link from a note. `target_name` is null once the target is removed.
 */
export type OutgoingLink = {
    link: Link;
    /**
     * Target Name
     */
    target_name: string | null;
};

/**
 * Paragraph
 */
export type Paragraph = {
    /**
     * Id
     */
    id: string;
    /**
     * Text
     */
    text: string;
};

/**
 * Place
 *
 * A spot on a map. The middle is 0, 0; x goes right and y goes down.
 */
export type Place = {
    /**
     * X
     */
    x: number;
    /**
     * Y
     */
    y: number;
};

/**
 * Preferences
 *
 * How the account wants the app to behave.
 */
export type Preferences = {
    theme: Theme;
    /**
     * Time Zone
     */
    time_zone: string | null;
};

/**
 * Registration
 *
 * Whether the account can still be created, so the app knows what to show.
 */
export type Registration = {
    /**
     * Open
     */
    open: boolean;
};

/**
 * ReviewState
 */
export type ReviewState = 'suggested' | 'accepted' | 'rejected';

/**
 * Saved
 *
 * What a save stored.
 *
 * `unseen` is the text that was the latest when this one arrived, if this one
 * was not edited from it. The two conflict, and both are kept.
 */
export type Saved = {
    version: Version;
    unseen: Version | null;
};

/**
 * SearchQuery
 *
 * Words to find, and which notes to look in.
 */
export type SearchQuery = {
    /**
     * Words
     */
    words: string;
    /**
     * Type Id
     */
    type_id?: string | null;
    /**
     * Created From
     */
    created_from?: string | null;
    /**
     * Created Before
     */
    created_before?: string | null;
    /**
     * Limit
     */
    limit?: number;
};

/**
 * Status
 */
export type Status = 'ok' | 'unavailable';

/**
 * TextMatch
 */
export type TextMatch = {
    /**
     * Note Id
     */
    note_id: string;
    /**
     * Name
     */
    name: string;
    /**
     * Paragraph Id
     */
    paragraph_id: string;
    /**
     * Snippet
     */
    snippet: string;
    /**
     * Created At
     */
    created_at: string;
};

/**
 * Theme
 *
 * Light or dark, or whatever the computer is set to.
 */
export type Theme = 'system' | 'light' | 'dark';

/**
 * TypeChoice
 *
 * The type to give a note. None makes it a plain note.
 */
export type TypeChoice = {
    /**
     * Type Id
     */
    type_id: string | null;
};

/**
 * ValidationError
 */
export type ValidationError = {
    /**
     * Location
     */
    loc: Array<string | number>;
    /**
     * Message
     */
    msg: string;
    /**
     * Error Type
     */
    type: string;
    /**
     * Input
     */
    input?: unknown;
    /**
     * Context
     */
    ctx?: {
        [key: string]: unknown;
    };
};

/**
 * ValueChanges
 *
 * New values by field ID. None empties a field. Other fields stay.
 */
export type ValueChanges = {
    /**
     * Values
     */
    values: {
        [key: string]: string | number | number | null;
    };
};

/**
 * Version
 *
 * One saved text of a note.
 */
export type Version = {
    /**
     * Id
     */
    id: string;
    /**
     * Note Id
     */
    note_id: string;
    /**
     * Number
     */
    number: number;
    /**
     * Based On Id
     */
    based_on_id: string | null;
    /**
     * Content
     */
    content: {
        [key: string]: JsonValue;
    };
    /**
     * Created At
     */
    created_at: string;
};

/**
 * Credentials
 */
export type CredentialsWritable = {
    /**
     * Email
     */
    email: string;
    /**
     * Password
     */
    password: string;
};

/**
 * NewAccount
 */
export type NewAccountWritable = {
    /**
     * Name
     */
    name: string;
    /**
     * Email
     */
    email: string;
    /**
     * Password
     */
    password: string;
};

export type HealthAliveData = {
    body?: never;
    path?: never;
    query?: never;
    url: '/health';
};

export type HealthAliveErrors = {
    /**
     * Validation Error
     */
    422: HttpValidationError;
};

export type HealthAliveError = HealthAliveErrors[keyof HealthAliveErrors];

export type HealthAliveResponses = {
    /**
     * Successful Response
     */
    200: Health;
};

export type HealthAliveResponse = HealthAliveResponses[keyof HealthAliveResponses];

export type HealthReadyData = {
    body?: never;
    path?: never;
    query?: never;
    url: '/health/ready';
};

export type HealthReadyErrors = {
    /**
     * Validation Error
     */
    422: HttpValidationError;
    /**
     * Service Unavailable
     */
    503: Health;
};

export type HealthReadyError = HealthReadyErrors[keyof HealthReadyErrors];

export type HealthReadyResponses = {
    /**
     * Successful Response
     */
    200: Health;
};

export type HealthReadyResponse = HealthReadyResponses[keyof HealthReadyResponses];

export type AccountsRegistrationData = {
    body?: never;
    path?: never;
    query?: never;
    url: '/auth/registration';
};

export type AccountsRegistrationErrors = {
    /**
     * Validation Error
     */
    422: HttpValidationError;
};

export type AccountsRegistrationError = AccountsRegistrationErrors[keyof AccountsRegistrationErrors];

export type AccountsRegistrationResponses = {
    /**
     * Successful Response
     */
    200: Registration;
};

export type AccountsRegistrationResponse = AccountsRegistrationResponses[keyof AccountsRegistrationResponses];

export type AccountsRegisterData = {
    body: NewAccountWritable;
    path?: never;
    query?: never;
    url: '/auth/register';
};

export type AccountsRegisterErrors = {
    /**
     * Conflict
     */
    409: unknown;
    /**
     * Validation Error
     */
    422: HttpValidationError;
};

export type AccountsRegisterError = AccountsRegisterErrors[keyof AccountsRegisterErrors];

export type AccountsRegisterResponses = {
    /**
     * Successful Response
     */
    201: Account;
};

export type AccountsRegisterResponse = AccountsRegisterResponses[keyof AccountsRegisterResponses];

export type AccountsSignInData = {
    body: CredentialsWritable;
    path?: never;
    query?: never;
    url: '/auth/sign-in';
};

export type AccountsSignInErrors = {
    /**
     * Unauthorized
     */
    401: unknown;
    /**
     * Validation Error
     */
    422: HttpValidationError;
};

export type AccountsSignInError = AccountsSignInErrors[keyof AccountsSignInErrors];

export type AccountsSignInResponses = {
    /**
     * Successful Response
     */
    200: Account;
};

export type AccountsSignInResponse = AccountsSignInResponses[keyof AccountsSignInResponses];

export type AccountsSignOutData = {
    body?: never;
    path?: never;
    query?: never;
    url: '/auth/sign-out';
};

export type AccountsSignOutErrors = {
    /**
     * Validation Error
     */
    422: HttpValidationError;
};

export type AccountsSignOutError = AccountsSignOutErrors[keyof AccountsSignOutErrors];

export type AccountsSignOutResponses = {
    /**
     * Successful Response
     */
    204: void;
};

export type AccountsSignOutResponse = AccountsSignOutResponses[keyof AccountsSignOutResponses];

export type AccountsCurrentData = {
    body?: never;
    path?: never;
    query?: never;
    url: '/auth/me';
};

export type AccountsCurrentErrors = {
    /**
     * Unauthorized
     */
    401: unknown;
    /**
     * Validation Error
     */
    422: HttpValidationError;
};

export type AccountsCurrentError = AccountsCurrentErrors[keyof AccountsCurrentErrors];

export type AccountsCurrentResponses = {
    /**
     * Successful Response
     */
    200: Account;
};

export type AccountsCurrentResponse = AccountsCurrentResponses[keyof AccountsCurrentResponses];

export type PreferencesCurrentData = {
    body?: never;
    path?: never;
    query?: never;
    url: '/preferences';
};

export type PreferencesCurrentErrors = {
    /**
     * Validation Error
     */
    422: HttpValidationError;
};

export type PreferencesCurrentError = PreferencesCurrentErrors[keyof PreferencesCurrentErrors];

export type PreferencesCurrentResponses = {
    /**
     * Successful Response
     */
    200: Preferences;
};

export type PreferencesCurrentResponse = PreferencesCurrentResponses[keyof PreferencesCurrentResponses];

export type PreferencesChangeData = {
    body: Preferences;
    path?: never;
    query?: never;
    url: '/preferences';
};

export type PreferencesChangeErrors = {
    /**
     * Validation Error
     */
    422: HttpValidationError;
};

export type PreferencesChangeError = PreferencesChangeErrors[keyof PreferencesChangeErrors];

export type PreferencesChangeResponses = {
    /**
     * Successful Response
     */
    200: Preferences;
};

export type PreferencesChangeResponse = PreferencesChangeResponses[keyof PreferencesChangeResponses];

export type NotesListingData = {
    body?: never;
    path?: never;
    query?: {
        order?: ListOrder;
        /**
         * Type
         */
        type?: string | 'none' | null;
        /**
         * Label
         */
        label?: string | null;
        /**
         * Collection
         */
        collection?: string | null;
        /**
         * After
         */
        after?: string | null;
        /**
         * Limit
         */
        limit?: number;
    };
    url: '/notes';
};

export type NotesListingErrors = {
    /**
     * Unprocessable Content
     */
    422: unknown;
};

export type NotesListingResponses = {
    /**
     * Successful Response
     */
    200: NotePage;
};

export type NotesListingResponse = NotesListingResponses[keyof NotesListingResponses];

export type NotesCreateData = {
    body: NewNote;
    path?: never;
    query?: never;
    url: '/notes';
};

export type NotesCreateErrors = {
    /**
     * Conflict
     */
    409: unknown;
    /**
     * Validation Error
     */
    422: HttpValidationError;
};

export type NotesCreateError = NotesCreateErrors[keyof NotesCreateErrors];

export type NotesCreateResponses = {
    /**
     * Successful Response
     */
    201: Version;
};

export type NotesCreateResponse = NotesCreateResponses[keyof NotesCreateResponses];

export type NotesSaveData = {
    body: Edit;
    path: {
        /**
         * Note Id
         */
        note_id: string;
    };
    query?: never;
    url: '/notes/{note_id}/versions';
};

export type NotesSaveErrors = {
    /**
     * Not Found
     */
    404: unknown;
    /**
     * Conflict
     */
    409: unknown;
    /**
     * Validation Error
     */
    422: HttpValidationError;
};

export type NotesSaveError = NotesSaveErrors[keyof NotesSaveErrors];

export type NotesSaveResponses = {
    /**
     * Successful Response
     */
    200: Saved;
};

export type NotesSaveResponse = NotesSaveResponses[keyof NotesSaveResponses];

export type NotesReadData = {
    body?: never;
    path: {
        /**
         * Note Id
         */
        note_id: string;
    };
    query?: never;
    url: '/notes/{note_id}';
};

export type NotesReadErrors = {
    /**
     * Not Found
     */
    404: unknown;
    /**
     * Validation Error
     */
    422: HttpValidationError;
};

export type NotesReadError = NotesReadErrors[keyof NotesReadErrors];

export type NotesReadResponses = {
    /**
     * Successful Response
     */
    200: Note;
};

export type NotesReadResponse = NotesReadResponses[keyof NotesReadResponses];

export type NotesReadVersionData = {
    body?: never;
    path: {
        /**
         * Note Id
         */
        note_id: string;
        /**
         * Version Id
         */
        version_id: string;
    };
    query?: never;
    url: '/notes/{note_id}/versions/{version_id}';
};

export type NotesReadVersionErrors = {
    /**
     * Not Found
     */
    404: unknown;
    /**
     * Validation Error
     */
    422: HttpValidationError;
};

export type NotesReadVersionError = NotesReadVersionErrors[keyof NotesReadVersionErrors];

export type NotesReadVersionResponses = {
    /**
     * Successful Response
     */
    200: Version;
};

export type NotesReadVersionResponse = NotesReadVersionResponses[keyof NotesReadVersionResponses];

export type NoteTypesAllTypesData = {
    body?: never;
    path?: never;
    query?: never;
    url: '/note-types';
};

export type NoteTypesAllTypesErrors = {
    /**
     * Validation Error
     */
    422: HttpValidationError;
};

export type NoteTypesAllTypesError = NoteTypesAllTypesErrors[keyof NoteTypesAllTypesErrors];

export type NoteTypesAllTypesResponses = {
    /**
     * Response Note Types All Types
     *
     * Successful Response
     */
    200: Array<NoteType>;
};

export type NoteTypesAllTypesResponse = NoteTypesAllTypesResponses[keyof NoteTypesAllTypesResponses];

export type NoteTypesCreateData = {
    body: NewNoteType;
    path?: never;
    query?: never;
    url: '/note-types';
};

export type NoteTypesCreateErrors = {
    /**
     * Conflict
     */
    409: unknown;
    /**
     * Validation Error
     */
    422: HttpValidationError;
};

export type NoteTypesCreateError = NoteTypesCreateErrors[keyof NoteTypesCreateErrors];

export type NoteTypesCreateResponses = {
    /**
     * Successful Response
     */
    201: NoteType;
};

export type NoteTypesCreateResponse = NoteTypesCreateResponses[keyof NoteTypesCreateResponses];

export type NoteTypesAddFieldData = {
    body: FieldDefinition;
    path: {
        /**
         * Type Id
         */
        type_id: string;
    };
    query?: never;
    url: '/note-types/{type_id}/fields';
};

export type NoteTypesAddFieldErrors = {
    /**
     * Not Found
     */
    404: unknown;
    /**
     * Conflict
     */
    409: unknown;
    /**
     * Validation Error
     */
    422: HttpValidationError;
};

export type NoteTypesAddFieldError = NoteTypesAddFieldErrors[keyof NoteTypesAddFieldErrors];

export type NoteTypesAddFieldResponses = {
    /**
     * Successful Response
     */
    201: NoteType;
};

export type NoteTypesAddFieldResponse = NoteTypesAddFieldResponses[keyof NoteTypesAddFieldResponses];

export type NoteTypesPropertiesData = {
    body?: never;
    path: {
        /**
         * Note Id
         */
        note_id: string;
    };
    query?: never;
    url: '/notes/{note_id}/properties';
};

export type NoteTypesPropertiesErrors = {
    /**
     * Not Found
     */
    404: unknown;
    /**
     * Validation Error
     */
    422: HttpValidationError;
};

export type NoteTypesPropertiesError = NoteTypesPropertiesErrors[keyof NoteTypesPropertiesErrors];

export type NoteTypesPropertiesResponses = {
    /**
     * Successful Response
     */
    200: NoteProperties;
};

export type NoteTypesPropertiesResponse = NoteTypesPropertiesResponses[keyof NoteTypesPropertiesResponses];

export type NoteTypesSetValuesData = {
    body: ValueChanges;
    path: {
        /**
         * Note Id
         */
        note_id: string;
    };
    query?: never;
    url: '/notes/{note_id}/properties';
};

export type NoteTypesSetValuesErrors = {
    /**
     * Not Found
     */
    404: unknown;
    /**
     * Validation Error
     */
    422: HttpValidationError;
};

export type NoteTypesSetValuesError = NoteTypesSetValuesErrors[keyof NoteTypesSetValuesErrors];

export type NoteTypesSetValuesResponses = {
    /**
     * Successful Response
     */
    200: NoteProperties;
};

export type NoteTypesSetValuesResponse = NoteTypesSetValuesResponses[keyof NoteTypesSetValuesResponses];

export type NoteTypesSetTypeData = {
    body: TypeChoice;
    path: {
        /**
         * Note Id
         */
        note_id: string;
    };
    query?: never;
    url: '/notes/{note_id}/type';
};

export type NoteTypesSetTypeErrors = {
    /**
     * Not Found
     */
    404: unknown;
    /**
     * Validation Error
     */
    422: HttpValidationError;
};

export type NoteTypesSetTypeError = NoteTypesSetTypeErrors[keyof NoteTypesSetTypeErrors];

export type NoteTypesSetTypeResponses = {
    /**
     * Successful Response
     */
    200: NoteProperties;
};

export type NoteTypesSetTypeResponse = NoteTypesSetTypeResponses[keyof NoteTypesSetTypeResponses];

export type DailyPagesTodayData = {
    body?: never;
    path?: never;
    query?: never;
    url: '/daily-pages/today';
};

export type DailyPagesTodayErrors = {
    /**
     * Conflict
     */
    409: unknown;
    /**
     * Validation Error
     */
    422: HttpValidationError;
};

export type DailyPagesTodayError = DailyPagesTodayErrors[keyof DailyPagesTodayErrors];

export type DailyPagesTodayResponses = {
    /**
     * Successful Response
     */
    200: DailyPage;
};

export type DailyPagesTodayResponse = DailyPagesTodayResponses[keyof DailyPagesTodayResponses];

export type DailyPagesOpenDayData = {
    body?: never;
    path: {
        /**
         * Day
         */
        day: string;
    };
    query?: never;
    url: '/daily-pages/{day}';
};

export type DailyPagesOpenDayErrors = {
    /**
     * Validation Error
     */
    422: HttpValidationError;
};

export type DailyPagesOpenDayError = DailyPagesOpenDayErrors[keyof DailyPagesOpenDayErrors];

export type DailyPagesOpenDayResponses = {
    /**
     * Successful Response
     */
    200: DailyPage;
};

export type DailyPagesOpenDayResponse = DailyPagesOpenDayResponses[keyof DailyPagesOpenDayResponses];

export type TagsAllGroupsData = {
    body?: never;
    path?: never;
    query?: never;
    url: '/tags';
};

export type TagsAllGroupsErrors = {
    /**
     * Validation Error
     */
    422: HttpValidationError;
};

export type TagsAllGroupsError = TagsAllGroupsErrors[keyof TagsAllGroupsErrors];

export type TagsAllGroupsResponses = {
    /**
     * Response Tags All Groups
     *
     * Successful Response
     */
    200: Array<Group>;
};

export type TagsAllGroupsResponse = TagsAllGroupsResponses[keyof TagsAllGroupsResponses];

export type TagsCreateData = {
    body: NewGroup;
    path?: never;
    query?: never;
    url: '/tags';
};

export type TagsCreateErrors = {
    /**
     * Conflict
     */
    409: unknown;
    /**
     * Validation Error
     */
    422: HttpValidationError;
};

export type TagsCreateError = TagsCreateErrors[keyof TagsCreateErrors];

export type TagsCreateResponses = {
    /**
     * Successful Response
     */
    201: Group;
};

export type TagsCreateResponse = TagsCreateResponses[keyof TagsCreateResponses];

export type TagsRemoveData = {
    body?: never;
    path: {
        /**
         * Group Id
         */
        group_id: string;
    };
    query?: never;
    url: '/tags/{group_id}';
};

export type TagsRemoveErrors = {
    /**
     * Not Found
     */
    404: unknown;
    /**
     * Validation Error
     */
    422: HttpValidationError;
};

export type TagsRemoveError = TagsRemoveErrors[keyof TagsRemoveErrors];

export type TagsRemoveResponses = {
    /**
     * Successful Response
     */
    204: void;
};

export type TagsRemoveResponse = TagsRemoveResponses[keyof TagsRemoveResponses];

export type TagsNotesData = {
    body?: never;
    path: {
        /**
         * Group Id
         */
        group_id: string;
    };
    query?: never;
    url: '/tags/{group_id}/notes';
};

export type TagsNotesErrors = {
    /**
     * Not Found
     */
    404: unknown;
    /**
     * Validation Error
     */
    422: HttpValidationError;
};

export type TagsNotesError = TagsNotesErrors[keyof TagsNotesErrors];

export type TagsNotesResponses = {
    /**
     * Response Tags Notes
     *
     * Successful Response
     */
    200: Array<GroupedNote>;
};

export type TagsNotesResponse = TagsNotesResponses[keyof TagsNotesResponses];

export type TagsRemoveNoteData = {
    body?: never;
    path: {
        /**
         * Group Id
         */
        group_id: string;
        /**
         * Note Id
         */
        note_id: string;
    };
    query?: never;
    url: '/tags/{group_id}/notes/{note_id}';
};

export type TagsRemoveNoteErrors = {
    /**
     * Not Found
     */
    404: unknown;
    /**
     * Validation Error
     */
    422: HttpValidationError;
};

export type TagsRemoveNoteError = TagsRemoveNoteErrors[keyof TagsRemoveNoteErrors];

export type TagsRemoveNoteResponses = {
    /**
     * Successful Response
     */
    204: void;
};

export type TagsRemoveNoteResponse = TagsRemoveNoteResponses[keyof TagsRemoveNoteResponses];

export type TagsAddNoteData = {
    body?: never;
    path: {
        /**
         * Group Id
         */
        group_id: string;
        /**
         * Note Id
         */
        note_id: string;
    };
    query?: never;
    url: '/tags/{group_id}/notes/{note_id}';
};

export type TagsAddNoteErrors = {
    /**
     * Not Found
     */
    404: unknown;
    /**
     * Validation Error
     */
    422: HttpValidationError;
};

export type TagsAddNoteError = TagsAddNoteErrors[keyof TagsAddNoteErrors];

export type TagsAddNoteResponses = {
    /**
     * Successful Response
     */
    204: void;
};

export type TagsAddNoteResponse = TagsAddNoteResponses[keyof TagsAddNoteResponses];

export type TagsOfNoteData = {
    body?: never;
    path: {
        /**
         * Note Id
         */
        note_id: string;
    };
    query?: never;
    url: '/notes/{note_id}/tags';
};

export type TagsOfNoteErrors = {
    /**
     * Not Found
     */
    404: unknown;
    /**
     * Validation Error
     */
    422: HttpValidationError;
};

export type TagsOfNoteError = TagsOfNoteErrors[keyof TagsOfNoteErrors];

export type TagsOfNoteResponses = {
    /**
     * Response Tags Of Note
     *
     * Successful Response
     */
    200: Array<Group>;
};

export type TagsOfNoteResponse = TagsOfNoteResponses[keyof TagsOfNoteResponses];

export type CollectionsAllGroupsData = {
    body?: never;
    path?: never;
    query?: never;
    url: '/collections';
};

export type CollectionsAllGroupsErrors = {
    /**
     * Validation Error
     */
    422: HttpValidationError;
};

export type CollectionsAllGroupsError = CollectionsAllGroupsErrors[keyof CollectionsAllGroupsErrors];

export type CollectionsAllGroupsResponses = {
    /**
     * Response Collections All Groups
     *
     * Successful Response
     */
    200: Array<Group>;
};

export type CollectionsAllGroupsResponse = CollectionsAllGroupsResponses[keyof CollectionsAllGroupsResponses];

export type CollectionsCreateData = {
    body: NewGroup;
    path?: never;
    query?: never;
    url: '/collections';
};

export type CollectionsCreateErrors = {
    /**
     * Conflict
     */
    409: unknown;
    /**
     * Validation Error
     */
    422: HttpValidationError;
};

export type CollectionsCreateError = CollectionsCreateErrors[keyof CollectionsCreateErrors];

export type CollectionsCreateResponses = {
    /**
     * Successful Response
     */
    201: Group;
};

export type CollectionsCreateResponse = CollectionsCreateResponses[keyof CollectionsCreateResponses];

export type CollectionsRemoveData = {
    body?: never;
    path: {
        /**
         * Group Id
         */
        group_id: string;
    };
    query?: never;
    url: '/collections/{group_id}';
};

export type CollectionsRemoveErrors = {
    /**
     * Not Found
     */
    404: unknown;
    /**
     * Validation Error
     */
    422: HttpValidationError;
};

export type CollectionsRemoveError = CollectionsRemoveErrors[keyof CollectionsRemoveErrors];

export type CollectionsRemoveResponses = {
    /**
     * Successful Response
     */
    204: void;
};

export type CollectionsRemoveResponse = CollectionsRemoveResponses[keyof CollectionsRemoveResponses];

export type CollectionsNotesData = {
    body?: never;
    path: {
        /**
         * Group Id
         */
        group_id: string;
    };
    query?: never;
    url: '/collections/{group_id}/notes';
};

export type CollectionsNotesErrors = {
    /**
     * Not Found
     */
    404: unknown;
    /**
     * Validation Error
     */
    422: HttpValidationError;
};

export type CollectionsNotesError = CollectionsNotesErrors[keyof CollectionsNotesErrors];

export type CollectionsNotesResponses = {
    /**
     * Response Collections Notes
     *
     * Successful Response
     */
    200: Array<GroupedNote>;
};

export type CollectionsNotesResponse = CollectionsNotesResponses[keyof CollectionsNotesResponses];

export type CollectionsRemoveNoteData = {
    body?: never;
    path: {
        /**
         * Group Id
         */
        group_id: string;
        /**
         * Note Id
         */
        note_id: string;
    };
    query?: never;
    url: '/collections/{group_id}/notes/{note_id}';
};

export type CollectionsRemoveNoteErrors = {
    /**
     * Not Found
     */
    404: unknown;
    /**
     * Validation Error
     */
    422: HttpValidationError;
};

export type CollectionsRemoveNoteError = CollectionsRemoveNoteErrors[keyof CollectionsRemoveNoteErrors];

export type CollectionsRemoveNoteResponses = {
    /**
     * Successful Response
     */
    204: void;
};

export type CollectionsRemoveNoteResponse = CollectionsRemoveNoteResponses[keyof CollectionsRemoveNoteResponses];

export type CollectionsAddNoteData = {
    body?: never;
    path: {
        /**
         * Group Id
         */
        group_id: string;
        /**
         * Note Id
         */
        note_id: string;
    };
    query?: never;
    url: '/collections/{group_id}/notes/{note_id}';
};

export type CollectionsAddNoteErrors = {
    /**
     * Not Found
     */
    404: unknown;
    /**
     * Validation Error
     */
    422: HttpValidationError;
};

export type CollectionsAddNoteError = CollectionsAddNoteErrors[keyof CollectionsAddNoteErrors];

export type CollectionsAddNoteResponses = {
    /**
     * Successful Response
     */
    204: void;
};

export type CollectionsAddNoteResponse = CollectionsAddNoteResponses[keyof CollectionsAddNoteResponses];

export type CollectionsOfNoteData = {
    body?: never;
    path: {
        /**
         * Note Id
         */
        note_id: string;
    };
    query?: never;
    url: '/notes/{note_id}/collections';
};

export type CollectionsOfNoteErrors = {
    /**
     * Not Found
     */
    404: unknown;
    /**
     * Validation Error
     */
    422: HttpValidationError;
};

export type CollectionsOfNoteError = CollectionsOfNoteErrors[keyof CollectionsOfNoteErrors];

export type CollectionsOfNoteResponses = {
    /**
     * Response Collections Of Note
     *
     * Successful Response
     */
    200: Array<Group>;
};

export type CollectionsOfNoteResponse = CollectionsOfNoteResponses[keyof CollectionsOfNoteResponses];

export type LinksCreateData = {
    body: NewLink;
    path?: never;
    query?: never;
    url: '/links';
};

export type LinksCreateErrors = {
    /**
     * Not Found
     */
    404: unknown;
    /**
     * Conflict
     */
    409: unknown;
    /**
     * Validation Error
     */
    422: HttpValidationError;
};

export type LinksCreateError = LinksCreateErrors[keyof LinksCreateErrors];

export type LinksCreateResponses = {
    /**
     * Successful Response
     */
    201: Link;
};

export type LinksCreateResponse = LinksCreateResponses[keyof LinksCreateResponses];

export type LinksRemoveData = {
    body?: never;
    path: {
        /**
         * Link Id
         */
        link_id: string;
    };
    query?: never;
    url: '/links/{link_id}';
};

export type LinksRemoveErrors = {
    /**
     * Not Found
     */
    404: unknown;
    /**
     * Validation Error
     */
    422: HttpValidationError;
};

export type LinksRemoveError = LinksRemoveErrors[keyof LinksRemoveErrors];

export type LinksRemoveResponses = {
    /**
     * Successful Response
     */
    204: void;
};

export type LinksRemoveResponse = LinksRemoveResponses[keyof LinksRemoveResponses];

export type LinksRenameData = {
    body: Naming;
    path: {
        /**
         * Link Id
         */
        link_id: string;
    };
    query?: never;
    url: '/links/{link_id}';
};

export type LinksRenameErrors = {
    /**
     * Not Found
     */
    404: unknown;
    /**
     * Validation Error
     */
    422: HttpValidationError;
};

export type LinksRenameError = LinksRenameErrors[keyof LinksRenameErrors];

export type LinksRenameResponses = {
    /**
     * Successful Response
     */
    200: Link;
};

export type LinksRenameResponse = LinksRenameResponses[keyof LinksRenameResponses];

export type LinksOutgoingData = {
    body?: never;
    path: {
        /**
         * Note Id
         */
        note_id: string;
    };
    query?: never;
    url: '/notes/{note_id}/links';
};

export type LinksOutgoingErrors = {
    /**
     * Not Found
     */
    404: unknown;
    /**
     * Validation Error
     */
    422: HttpValidationError;
};

export type LinksOutgoingError = LinksOutgoingErrors[keyof LinksOutgoingErrors];

export type LinksOutgoingResponses = {
    /**
     * Response Links Outgoing
     *
     * Successful Response
     */
    200: Array<OutgoingLink>;
};

export type LinksOutgoingResponse = LinksOutgoingResponses[keyof LinksOutgoingResponses];

export type LinksBacklinksData = {
    body?: never;
    path: {
        /**
         * Note Id
         */
        note_id: string;
    };
    query?: never;
    url: '/notes/{note_id}/backlinks';
};

export type LinksBacklinksErrors = {
    /**
     * Not Found
     */
    404: unknown;
    /**
     * Validation Error
     */
    422: HttpValidationError;
};

export type LinksBacklinksError = LinksBacklinksErrors[keyof LinksBacklinksErrors];

export type LinksBacklinksResponses = {
    /**
     * Response Links Backlinks
     *
     * Successful Response
     */
    200: Array<Backlink>;
};

export type LinksBacklinksResponse = LinksBacklinksResponses[keyof LinksBacklinksResponses];

export type MapsPositionsData = {
    body?: never;
    path: {
        /**
         * Note Id
         */
        note_id: string;
    };
    query?: never;
    url: '/notes/{note_id}/map';
};

export type MapsPositionsErrors = {
    /**
     * Not Found
     */
    404: unknown;
    /**
     * Validation Error
     */
    422: HttpValidationError;
};

export type MapsPositionsError = MapsPositionsErrors[keyof MapsPositionsErrors];

export type MapsPositionsResponses = {
    /**
     * Response Maps Positions
     *
     * Successful Response
     */
    200: Array<BoxPosition>;
};

export type MapsPositionsResponse = MapsPositionsResponses[keyof MapsPositionsResponses];

export type MapsPlaceData = {
    body: Place;
    path: {
        /**
         * Note Id
         */
        note_id: string;
        /**
         * Box Note Id
         */
        box_note_id: string;
    };
    query?: never;
    url: '/notes/{note_id}/map/{box_note_id}';
};

export type MapsPlaceErrors = {
    /**
     * Not Found
     */
    404: unknown;
    /**
     * Validation Error
     */
    422: HttpValidationError;
};

export type MapsPlaceError = MapsPlaceErrors[keyof MapsPlaceErrors];

export type MapsPlaceResponses = {
    /**
     * Successful Response
     */
    200: BoxPosition;
};

export type MapsPlaceResponse = MapsPlaceResponses[keyof MapsPlaceResponses];

export type SearchFindData = {
    body: SearchQuery;
    path?: never;
    query?: never;
    url: '/search';
};

export type SearchFindErrors = {
    /**
     * Validation Error
     */
    422: HttpValidationError;
};

export type SearchFindError = SearchFindErrors[keyof SearchFindErrors];

export type SearchFindResponses = {
    /**
     * Response Search Find
     *
     * Successful Response
     */
    200: Array<TextMatch>;
};

export type SearchFindResponse = SearchFindResponses[keyof SearchFindResponses];

export type ImagesAddData = {
    body: Blob | File;
    path: {
        /**
         * Note Id
         */
        note_id: string;
        /**
         * Image Id
         */
        image_id: string;
    };
    query?: never;
    url: '/notes/{note_id}/images/{image_id}';
};

export type ImagesAddErrors = {
    /**
     * Not Found
     */
    404: unknown;
    /**
     * Conflict
     */
    409: unknown;
    /**
     * Content Too Large
     */
    413: unknown;
    /**
     * Unsupported Media Type
     */
    415: unknown;
    /**
     * Validation Error
     */
    422: HttpValidationError;
};

export type ImagesAddError = ImagesAddErrors[keyof ImagesAddErrors];

export type ImagesAddResponses = {
    /**
     * Successful Response
     */
    204: void;
};

export type ImagesAddResponse = ImagesAddResponses[keyof ImagesAddResponses];

export type ImagesReadData = {
    body?: never;
    path: {
        /**
         * Image Id
         */
        image_id: string;
    };
    query?: never;
    url: '/images/{image_id}';
};

export type ImagesReadErrors = {
    /**
     * Not Found
     */
    404: unknown;
    /**
     * Validation Error
     */
    422: HttpValidationError;
};

export type ImagesReadError = ImagesReadErrors[keyof ImagesReadErrors];

export type ImagesReadResponses = {
    /**
     * Successful Response
     */
    200: Blob | File;
};

export type ImagesReadResponse = ImagesReadResponses[keyof ImagesReadResponses];
