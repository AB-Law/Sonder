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
 * Credentials
 */
export type Credentials = {
    /**
     * Email
     */
    email: string;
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
 * Status
 */
export type Status = 'ok' | 'unavailable';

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
