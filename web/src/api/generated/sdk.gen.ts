// @ts-nocheck
// Made by `make client`. Do not edit.

import type { Client, ClientMeta, Options as Options2, RequestResult, TDataShape } from './client';
import { client } from './client.gen';
import type { AccountsCurrentData, AccountsCurrentErrors, AccountsCurrentResponses, AccountsRegisterData, AccountsRegisterErrors, AccountsRegisterResponses, AccountsRegistrationData, AccountsRegistrationErrors, AccountsRegistrationResponses, AccountsSignInData, AccountsSignInErrors, AccountsSignInResponses, AccountsSignOutData, AccountsSignOutErrors, AccountsSignOutResponses, HealthAliveData, HealthAliveErrors, HealthAliveResponses, HealthReadyData, HealthReadyErrors, HealthReadyResponses, NotesCreateData, NotesCreateErrors, NotesCreateResponses, NotesReadData, NotesReadErrors, NotesReadResponses, NotesReadVersionData, NotesReadVersionErrors, NotesReadVersionResponses, NotesSaveData, NotesSaveErrors, NotesSaveResponses } from './types.gen';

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
