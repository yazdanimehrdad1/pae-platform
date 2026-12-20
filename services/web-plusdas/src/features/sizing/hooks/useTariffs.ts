import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { optimizerApi, utilityRatesApi } from '@/api';
import type { Tariff, TariffWriteRequest } from '@/api/types/optimizer';
import type { UtilityRateSearchParams } from '@/api/types/utilityRates';

export const tariffKeys = {
  tariffs: ['tariffs'] as const,
  tariff: (tariffId: number) => ['tariffs', tariffId] as const,
  version: (tariffId: number, version: number) => ['tariffs', tariffId, 'versions', version] as const,
  rateSearch: (params: UtilityRateSearchParams) => ['utility-rates', 'search', params] as const,
  rate: (label: string) => ['utility-rates', 'rate', label] as const,
  rateStatus: (label: string) => ['utility-rates', 'status', label] as const,
};

// The rate database changes rarely: keep its answers for an hour (each call reads URDB).
const RATE_STALE_MS = 60 * 60 * 1000;

export function useTariffs() {
  return useQuery({ queryKey: tariffKeys.tariffs, queryFn: optimizerApi.listTariffs });
}

export function useTariff(tariffId: number | null) {
  return useQuery({
    queryKey: tariffKeys.tariff(tariffId ?? 0),
    queryFn: () => optimizerApi.getTariff(tariffId ?? 0),
    enabled: tariffId !== null,
  });
}

/** One version of a tariff: the values a study pinned. Versions never change, so it is fetched once. */
export function useTariffVersion(tariffId: number | null, version: number | null) {
  return useQuery({
    queryKey: tariffKeys.version(tariffId ?? 0, version ?? 0),
    queryFn: () => optimizerApi.getTariffVersion(tariffId ?? 0, version ?? 0),
    enabled: tariffId !== null && version !== null,
    staleTime: Infinity,
  });
}

export function useUtilityRateSearch(params: UtilityRateSearchParams | null) {
  return useQuery({
    queryKey: tariffKeys.rateSearch(params ?? {}),
    queryFn: () => utilityRatesApi.search(params ?? {}),
    enabled: params !== null,
    staleTime: RATE_STALE_MS,
  });
}

export function useUtilityRate(label: string | null) {
  return useQuery({
    queryKey: tariffKeys.rate(label ?? ''),
    queryFn: () => utilityRatesApi.get(label ?? ''),
    enabled: label !== null,
    staleTime: RATE_STALE_MS,
  });
}

/** Whether an imported tariff's rate is still current (checked when the tariff is shown). */
export function useUtilityRateStatus(label: string | null) {
  return useQuery({
    queryKey: tariffKeys.rateStatus(label ?? ''),
    queryFn: () => utilityRatesApi.status(label ?? ''),
    enabled: label !== null,
    staleTime: RATE_STALE_MS,
  });
}

export function useTariffMutations() {
  const queryClient = useQueryClient();
  const stored = (tariff: Tariff) => {
    queryClient.setQueryData(tariffKeys.tariff(tariff.id), tariff);
    void queryClient.invalidateQueries({ queryKey: tariffKeys.tariffs });
  };
  return {
    create: useMutation({ mutationFn: (body: TariffWriteRequest) => optimizerApi.createTariff(body), onSuccess: stored }),
    /** Fetch the rate from the gateway and import it as a new tariff. */
    importRate: useMutation({
      mutationFn: async (label: string) => optimizerApi.importUrdbTariff({ rate: await utilityRatesApi.get(label) }),
      onSuccess: stored,
    }),
    /** Fetch the rate (the same one, or the one replacing it) and store it as a new version
     * when anything changed. */
    refresh: useMutation({
      mutationFn: async ({ tariffId, label }: { tariffId: number; label: string }) =>
        optimizerApi.refreshUrdbTariff(tariffId, { rate: await utilityRatesApi.get(label) }),
      onSuccess: tariff => {
        stored(tariff);
        void queryClient.invalidateQueries({ queryKey: ['utility-rates', 'status'] });
      },
    }),
    remove: useMutation({
      mutationFn: (tariffId: number) => optimizerApi.deleteTariff(tariffId),
      onSuccess: () => void queryClient.invalidateQueries({ queryKey: tariffKeys.tariffs }),
    }),
  };
}
