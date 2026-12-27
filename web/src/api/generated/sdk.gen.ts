// @ts-nocheck
// Made by `make client`. Do not edit.

import type { Client, ClientMeta, Options as Options2, RequestResult, TDataShape } from './client';
import { client } from './client.gen';
import type { HealthAliveData, HealthAliveResponses, HealthReadyData, HealthReadyErrors, HealthReadyResponses } from './types.gen';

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
export const healthAlive = <ThrowOnError extends boolean = false>(options?: Options<HealthAliveData, ThrowOnError>): RequestResult<HealthAliveResponses, unknown, ThrowOnError> => (options?.client ?? client).get<HealthAliveResponses, unknown, ThrowOnError>({ url: '/health', ...options });

/**
 * Ready
 */
export const healthReady = <ThrowOnError extends boolean = false>(options?: Options<HealthReadyData, ThrowOnError>): RequestResult<HealthReadyResponses, HealthReadyErrors, ThrowOnError> => (options?.client ?? client).get<HealthReadyResponses, HealthReadyErrors, ThrowOnError>({ url: '/health/ready', ...options });
