import { QueryClient } from "@tanstack/react-query";
import { isClientError } from "@/api/client";

// React Query's default: a failed query is tried 3 more times.
const MAX_QUERY_RETRIES = 3;

/** Retry a failed query unless the API answered 4xx: a missing resource, a refused permission or
 * an ended session (401, which also sends the user to login) won't change on a retry. */
export function shouldRetryQuery(failureCount: number, error: unknown): boolean {
  return !isClientError(error) && failureCount < MAX_QUERY_RETRIES;
}

export function createQueryClient(): QueryClient {
  return new QueryClient({ defaultOptions: { queries: { retry: shouldRetryQuery } } });
}
