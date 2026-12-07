import type { ApiError } from './types/errors';
import { getRuntimeConfig } from '@/shared/config/runtime';

// Same-origin API bases from runtime config, never build-time values: backend-ot at `/api`,
// the powerflow simulator at `/powerflow-api` (nginx/Vite forward it to powerflow's /api), and
// intelli-gateway at `/intelli-gateway-api` (forwarded to its /api; the PV forecast).
export const BASE_URL = getRuntimeConfig().apiBaseUrl;
export const POWERFLOW_BASE_URL = getRuntimeConfig().powerflowBaseUrl;
export const INTELLI_GATEWAY_BASE_URL = getRuntimeConfig().intelliGatewayBaseUrl;

const unauthorizedListeners = new Set<() => void>();

/** Called whenever a request answers 401. Returns the unsubscribe function. */
export function onUnauthorized(listener: () => void): () => void {
  unauthorizedListeners.add(listener);
  return () => { unauthorizedListeners.delete(listener); };
}

export function isUnauthorized(error: unknown): boolean {
  return typeof error === "object" && error !== null && (error as ApiError).status === 401;
}

async function send(baseUrl: string, path: string, init?: RequestInit): Promise<Response> {
  const response = await fetch(`${baseUrl}${path}`, {
    cache: 'no-store',
    headers: { 'Content-Type': 'application/json', ...init?.headers },
    ...init,
  });

  if (!response.ok) {
    const body: ApiError = await response.json().catch(() => ({
      code: String(response.status),
      message: response.statusText,
    }));
    // No valid session (it expired, or the user was logged out or disabled): every API answers
    // 401, through nginx's login check or intelli-gateway itself. The auth context listens.
    if (response.status === 401) unauthorizedListeners.forEach(listener => listener());
    throw { ...body, status: response.status };
  }
  return response;
}

export async function request<T>(path: string, init?: RequestInit): Promise<T> {
  return (await send(BASE_URL, path, init)).json();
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
    action: (path: string, method: 'GET' | 'POST' = 'GET') => nothing(path, { method }),
  };
}

export const client = createClient(BASE_URL);
export const powerflowClient = createClient(POWERFLOW_BASE_URL);
export const intelliGatewayClient = createClient(INTELLI_GATEWAY_BASE_URL);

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
  return error instanceof Error ? error.message : fallback;
}
