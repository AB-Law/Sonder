// @ts-nocheck
// Made by `make client`. Do not edit.

export type ClientOptions = {
    baseUrl: `${string}://node_modules` | (string & {});
};

/**
 * Health
 */
export type Health = {
    status: Status;
};

/**
 * Status
 */
export type Status = 'ok' | 'unavailable';

export type HealthAliveData = {
    body?: never;
    path?: never;
    query?: never;
    url: '/health';
};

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
