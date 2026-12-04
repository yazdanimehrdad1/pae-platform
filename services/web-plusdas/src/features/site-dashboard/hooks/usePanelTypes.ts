import { useMemo } from 'react';
import { useQuery } from '@tanstack/react-query';
import { siteDashboardsApi } from '@/api/siteDashboards';
import type { DashboardPanelType, PanelTypeSpec } from '@/api/types/siteDashboards';

const NO_SPECS: PanelTypeSpec[] = [];

export interface PanelTypes {
  /** Every panel type backend-ot accepts, in the order to offer them. */
  specs: PanelTypeSpec[];
  /** The spec of a type; undefined until loaded. */
  specOf: (type: DashboardPanelType) => PanelTypeSpec | undefined;
  isLoading: boolean;
  isError: boolean;
}

// The panel types and their limits (what targets each takes and how many, bounds and defaults of
// its numbers), read from backend-ot: the panel models a save is checked against. They change only
// with a backend-ot release, so they load once per session.
export function usePanelTypes(): PanelTypes {
  const { data = NO_SPECS, isLoading, isError } = useQuery({
    queryKey: ['site-dashboard-panel-types'],
    queryFn: siteDashboardsApi.panelTypes,
    staleTime: Infinity,
  });
  const byType = useMemo(() => new Map(data.map(spec => [spec.type, spec])), [data]);
  return { specs: data, specOf: type => byType.get(type), isLoading, isError };
}
