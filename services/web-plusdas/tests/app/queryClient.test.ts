import { describe, expect, it } from 'vitest';
import { ApiError } from '@/api/client';
import { createQueryClient, shouldRetryQuery } from '@/app/queryClient';

describe('shouldRetryQuery', () => {
  it('never retries a 4xx answer', () => {
    expect(shouldRetryQuery(0, new ApiError(404, { detail: 'not found' }))).toBe(false);
    expect(shouldRetryQuery(0, new ApiError(401, {}))).toBe(false);
    expect(shouldRetryQuery(0, { status: 403, detail: 'requires the admin role' })).toBe(false);
  });

  it('retries server errors and network failures up to 3 times', () => {
    expect(shouldRetryQuery(0, new ApiError(503, {}))).toBe(true);
    expect(shouldRetryQuery(2, new TypeError('Failed to fetch'))).toBe(true);
    expect(shouldRetryQuery(3, new ApiError(503, {}))).toBe(false);
  });

  it('is the app query client\'s default', () => {
    expect(createQueryClient().getDefaultOptions().queries?.retry).toBe(shouldRetryQuery);
  });
});
