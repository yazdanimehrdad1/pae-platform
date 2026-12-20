// Wire types of the optimizer's API (the BESS sizing tool), aliased from its contract.
import type { components } from '@contracts/optimizer';

type Schemas = components['schemas'];

export type SizingStudy = Schemas['Study'];
export type SizingStudySummary = Schemas['StudySummary'];
export type SizingStudyWriteRequest = Schemas['StudyWriteRequest'];
export type SizingStudyInputs = Schemas['StudyInputs'];
export type HistorianProfileSource = Schemas['HistorianProfileSource'];
export type HistorianComponent = Schemas['HistorianComponent'];
export type ManualProfileSource = Schemas['ManualProfileSource'];
export type ManualSample = Schemas['ManualSample'];
export type GridLimits = Schemas['GridLimits'];
export type SizingSiteOutcome = Schemas['SiteOutcome'];
export type TypicalProfileSource = Schemas['TypicalProfileSource'];
export type TypicalLoadType = TypicalProfileSource['load_type'];
export type TypicalPvSource = Schemas['TypicalPvSource'];
export type TypicalPvClimate = NonNullable<TypicalPvSource['climate']>;
export type BatteryAssumptions = Schemas['BatteryAssumptions'];
export type FinanceAssumptions = Schemas['FinanceAssumptions'];
export type SizeCandidates = Schemas['SizeCandidates'];
export type SizingChecklist = Schemas['Checklist'];
export type SizingChecklistItem = Schemas['ChecklistItem'];
export type SizingResult = Schemas['SizingResult'];
export type SizingCandidateResult = Schemas['CandidateResult'];
export type SizingShortfall = Schemas['Shortfall'];
export type SizingProfilePreview = Schemas['ProfilePreview'];
export type SizingProfilePreviewRequest = Schemas['ProfilePreviewRequest'];
export type SizingPreviewDay = Schemas['PreviewDay'];
export type SizingMonthResult = Schemas['MonthResult'];
export type SizingDayProfile = Schemas['DayProfile'];
export type SizingDataQuality = Schemas['DataQuality'];
export type SizingTariffInfo = Schemas['SizingTariff'];
export type TariffSummary = Schemas['TariffSummary'];
export type Tariff = Schemas['Tariff'];
export type TariffBody = Schemas['TariffBody'];
export type TariffRef = Schemas['TariffRef'];
export type TariffVersion = Schemas['TariffVersion'];
export type TariffWriteRequest = Schemas['TariffWriteRequest'];
export type UrdbImportRequest = Schemas['UrdbImportRequest'];
export type TariffRateTier = Schemas['RateTier'];
// The EMS scheduler's backtest (the sizing page's "Test with the EMS").
export type BacktestRequest = Schemas['BacktestRequest'];
export type BacktestBattery = Schemas['BacktestBattery'];
export type BacktestResponse = Schemas['BacktestResponse'];
export type BacktestRun = Schemas['BacktestRun'];
export type BacktestRunName = BacktestRun['name'];
