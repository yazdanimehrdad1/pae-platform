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
export type PeakShavingTariff = Schemas['PeakShavingTariff'];
export type BatteryAssumptions = Schemas['BatteryAssumptions'];
export type FinanceAssumptions = Schemas['FinanceAssumptions'];
export type SizeCandidates = Schemas['SizeCandidates'];
export type SizingChecklist = Schemas['Checklist'];
export type SizingChecklistItem = Schemas['ChecklistItem'];
export type SizingResult = Schemas['SizingResult'];
export type SizingCandidateResult = Schemas['CandidateResult'];
export type SizingMonthResult = Schemas['MonthResult'];
export type SizingDayProfile = Schemas['DayProfile'];
export type SizingDataQuality = Schemas['DataQuality'];
