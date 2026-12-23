import { keepPreviousData, useQuery } from '@tanstack/react-query';
import { optimizerApi } from '@/api';
import type { BacktestRequest } from '@/api/types/optimizer';

export const formulationKeys = {
  replan: (request: BacktestRequest | null, solveIndex: number) => ['optimizer', 'formulation', request, solveIndex] as const,
  study: (studyId: number) => ['sizing', 'study', studyId, 'formulation'] as const,
};

/** The LP one re-plan of a backtest's on-site run solved (null request: nothing to show yet).
 * The previous re-plan stays on screen while the next one loads. */
export function useLpFormulation(request: BacktestRequest | null, solveIndex: number) {
  return useQuery({
    queryKey: formulationKeys.replan(request, solveIndex),
    queryFn: () =>
      request === null
        ? Promise.reject(new Error('No run to write out.'))
        : optimizerApi.formulation({ ...request, solve_index: solveIndex }),
    enabled: request !== null,
    staleTime: Infinity,
    placeholderData: keepPreviousData,
  });
}

/** A sizing study's last run written out. */
export function useSizingFormulation(studyId: number | null) {
  return useQuery({
    queryKey: formulationKeys.study(studyId ?? 0),
    queryFn: () => optimizerApi.studyFormulation(studyId ?? 0),
    enabled: studyId !== null,
  });
}
