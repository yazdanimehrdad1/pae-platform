import type { components } from '@contracts/backend-ot';

type Schemas = components['schemas'];

// Wire types: generated from backend-ot's contract, never hand-written.
export type SiteDashboardRecord = Schemas['SiteDashboardResponse'];
export type SiteDashboardCreateRequest = Schemas['SiteDashboardCreateRequest'];
export type SiteDashboardUpdateRequest = Schemas['SiteDashboardUpdateRequest'];
export type SiteDashboardOrderRequest = Schemas['SiteDashboardOrderRequest'];
export type SiteDashboardRankingRequest = Schemas['SiteDashboardRankingRequest'];
export type DashboardDefinition = Schemas['DashboardDefinition'];
export type DashboardTime = Schemas['DashboardTime'];
export type DashboardPanel = NonNullable<DashboardDefinition['panels']>[number];
export type DashboardPanelType = DashboardPanel['type'];
export type GridPosition = Schemas['GridPosition'];
export type Threshold = Schemas['Threshold'];
export type TimeseriesPanel = Schemas['TimeseriesPanel'];
export type StatPanel = Schemas['StatPanel'];
export type GaugePanel = Schemas['GaugePanel'];
export type LatestTablePanel = Schemas['LatestTablePanel'];
export type AlarmsPanel = Schemas['AlarmsPanel'];
export type TextPanel = Schemas['TextPanel'];
export type DashboardTarget = TimeseriesPanel['targets'][number];
export type DashboardTargetKind = DashboardTarget['kind'];
export type PointTarget = Schemas['PointTarget'];
export type SiteFunctionTarget = Schemas['SiteFunctionTarget'];
export type PvForecastTarget = Schemas['PvForecastTarget'];
export type LoadForecastTarget = Schemas['LoadForecastTarget'];
export type PanelReduce = NonNullable<StatPanel['reduce']>;
export type RefreshSeconds = NonNullable<DashboardTime['refresh_seconds']>;
export type HeatmapPanel = Schemas['HeatmapPanel'];
export type BarGaugePanel = Schemas['BarGaugePanel'];
export type StateTimelinePanel = Schemas['StateTimelinePanel'];
export type TablePanel = Schemas['TablePanel'];
export type HistogramPanel = Schemas['HistogramPanel'];
export type DataFreshnessPanel = Schemas['DataFreshnessPanel'];
// What each panel type takes and its limits (GET /site-dashboards/panel-types), read by backend-ot
// from the panel models a save is checked against.
export type PanelTypeSpec = Schemas['PanelTypeSpec'];
export type PanelNumberSpec = Schemas['PanelNumberSpec'];
export type TargetRule = Schemas['PanelTargetsSpec']['accepts'];
