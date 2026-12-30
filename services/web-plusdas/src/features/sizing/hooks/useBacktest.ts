import { useMutation } from '@tanstack/react-query';
import { optimizerApi } from '@/api';
import type { BacktestRequest } from '@/api/types/optimizer';

/** Runs a backtest (nothing is stored: the result lives in the mutation until the next run). */
export function useBacktest() {
  return useMutation({ mutationFn: (body: BacktestRequest) => optimizerApi.backtest(body) });
}
