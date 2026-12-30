import type { ApiErrorBody } from './types/errors';
import { getRuntimeConfig } from '@/shared/config/runtime';

// Same-origin API bases from runtime config, never build-time values: backend-ot at `/api`,
// the powerflow simulator at `/powerflow-api` (nginx/Vite forward it to powerflow's /api), and
// intelli-gateway at `/intelli-gateway-api` (forwarded to its /api; the PV forecast), and the
// optimizer at `/optimizer-api` (forwarded to its /api; the Sizing page).
export const BASE_URL = getRuntimeConfig().apiBaseUrl;
export const POWERFLOW_BASE_URL = getRuntimeConfig().powerflowBaseUrl;
export const INTELLI_GATEWAY_BASE_URL = getRuntimeConfig().intelliGatewayBaseUrl;
export const OPTIMIZER_BASE_URL = getRuntimeConfig().optimizerBaseUrl;

/** A request the API answered with an error status. Carries FastAPI's body as is (`detail`, and
 * intelli-gateway's `request_id`), so `getErrorMessage` and the callers that look at
 * `detail` read it the same way; the message is the string `detail`, else the status line. */
export class ApiError extends Error {
  readonly status: number;
  readonly detail: ApiErrorBody['detail'];
  readonly request_id?: string;
  readonly code?: string;

  constructor(status: number, body: ApiErrorBody, message?: string) {
    super(message ?? (typeof body.detail === 'string' ? body.detail : `Request failed with status ${status}`));
    this.name = 'ApiError';
    this.status = status;
    this.detail = body.detail;
    if (typeof body.request_id === 'string') this.request_id = body.request_id;
    if (typeof body.code === 'string') this.code = body.code;
  }
}

/** The error body of a failed response: FastAPI's JSON, or nothing when it isn't JSON (an nginx page). */
export async function readErrorBody(response: Response): Promise<ApiErrorBody> {
  const body: unknown = await response.json().catch(() => null);
  return body && typeof body === 'object' && !Array.isArray(body) ? (body as ApiErrorBody) : {};
}

const unauthorizedListeners = new Set<() => void>();

/** Called whenever a request answers 401. Returns the unsubscribe function. */
export function onUnauthorized(listener: () => void): () => void {
  unauthorizedListeners.add(listener);
  return () => { unauthorizedListeners.delete(listener); };
}

/** No valid session (it expired, or the user was logged out or disabled): every API answers 401,
 * through nginx's login check or intelli-gateway itself. The auth context listens. Every
 * request path (this client, `streamSse`) calls this on a 401. */
export function notifyUnauthorized(): void {
  unauthorizedListeners.forEach(listener => listener());
}

function statusOf(error: unknown): number | undefined {
  if (typeof error !== 'object' || error === null) return undefined;
  const { status } = error as { status?: unknown };
  return typeof status === 'number' ? status : undefined;
}

/** The error's machine-readable `code` (see ApiErrorBody), if it has one. */
export function errorCode(error: unknown): string | undefined {
  return error instanceof ApiError ? error.code : undefined;
}

export function isUnauthorized(error: unknown): boolean {
  return statusOf(error) === 401;
}

/** A 4xx answer: the request itself is wrong (or not allowed), so sending it again won't help. */
export function isClientError(error: unknown): boolean {
  const status = statusOf(error);
  return status !== undefined && status >= 400 && status < 500;
}

async function send(baseUrl: string, path: string, init?: RequestInit): Promise<Response> {
  const response = await fetch(`${baseUrl}${path}`, {
    cache: 'no-store',
    headers: { 'Content-Type': 'application/json', ...init?.headers },
    ...init,
  });

  if (!response.ok) {
    const body = await readErrorBody(response);
    if (response.status === 401) notifyUnauthorized();
    throw new ApiError(response.status, body);
  }
  return response;
}

export async function request<T>(path: string, init?: RequestInit): Promise<T> {
  return (await send(BASE_URL, path, init)).json();
}

/** A file an API answered with: its bytes and the name its Content-Disposition gives (null: none). */
export interface DownloadedFile {
  blob: Blob;
  fileName: string | null;
}

/** The filename of an `attachment; filename="x.csv"` Content-Disposition header, or null. */
export function attachmentFileName(contentDisposition: string | null): string | null {
  const match = /filename="([^"]+)"/.exec(contentDisposition ?? '');
  return match ? match[1] : null;
}

// One API's verbs on its own base URL.
export function createClient(baseUrl: string) {
  const json = async <T>(path: string, init?: RequestInit): Promise<T> =>
    (await send(baseUrl, path, init)).json();
  const nothing = async (path: string, init?: RequestInit): Promise<void> => {
    await send(baseUrl, path, init);
  };
  return {
    get: <T>(path: string) => json<T>(path),
    // A text body, e.g. text/csv.
    getText: async (path: string): Promise<string> => (await send(baseUrl, path)).text(),
    post: <T>(path: string, body: unknown) =>
      json<T>(path, { method: 'POST', body: JSON.stringify(body) }),
    // A JSON body answered with a file to download (e.g. a CSV or a zip).
    postForFile: async (path: string, body: unknown): Promise<DownloadedFile> => {
      const response = await send(baseUrl, path, { method: 'POST', body: JSON.stringify(body) });
      return { blob: await response.blob(), fileName: attachmentFileName(response.headers.get('Content-Disposition')) };
    },
    // A text body sent as is (e.g. a CSV file), answered with JSON.
    postText: <T>(path: string, text: string, contentType = 'text/csv') =>
      json<T>(path, { method: 'POST', body: text, headers: { 'Content-Type': contentType } }),
    put: <T>(path: string, body: unknown) =>
      json<T>(path, { method: 'PUT', body: JSON.stringify(body) }),
    // A PUT answered with no body (204).
    putNoContent: (path: string, body: unknown) =>
      nothing(path, { method: 'PUT', body: JSON.stringify(body) }),
    patch: <T>(path: string, body: unknown) =>
      json<T>(path, { method: 'PATCH', body: JSON.stringify(body) }),
    delete: (path: string) => nothing(path, { method: 'DELETE' }),
    // A DELETE answered with JSON (e.g. the knowledge draft's new state).
    deleteJson: <T>(path: string) => json<T>(path, { method: 'DELETE' }),
    action: (path: string, method: 'GET' | 'POST' = 'GET', body?: unknown) =>
      nothing(path, { method, ...(body === undefined ? {} : { body: JSON.stringify(body) }) }),
  };
}

export const client = createClient(BASE_URL);
export const powerflowClient = createClient(POWERFLOW_BASE_URL);
export const intelliGatewayClient = createClient(INTELLI_GATEWAY_BASE_URL);
export const optimizerClient = createClient(OPTIMIZER_BASE_URL);

// A server-side failure (5xx) that carries the request id (intelli-gateway): the message gets it
// appended, so a user can quote it and the server's log entry can be found.
function withRequestId(message: string, error: object): string {
  const { status, request_id: requestId } = error as { status?: unknown; request_id?: unknown };
  if (typeof status === 'number' && status >= 500 && typeof requestId === 'string' && requestId) {
    return `${message} (request id ${requestId})`;
  }
  return message;
}

export function getErrorMessage(error: unknown, fallback = 'Something went wrong'): string {
  if (error && typeof error === 'object' && 'detail' in error) {
    const detail = (error as { detail: unknown }).detail;
    if (typeof detail === 'string') return withRequestId(detail, error);
    if (detail && typeof detail === 'object' && 'message' in detail) {
      return String((detail as { message: unknown }).message);
    }
    // FastAPI validation errors: [{loc, msg, ...}, ...]
    if (Array.isArray(detail) && detail.length > 0) {
      return detail
        .map((item) => (item && typeof item === 'object' && 'msg' in item ? String(item.msg) : ''))
        .filter(Boolean)
        .join('; ');
    }
  }
  // An API error without a usable `detail` (e.g. an nginx error page): the caller's words.
  if (error instanceof ApiError) return fallback;
  return error instanceof Error ? error.message : fallback;
}
