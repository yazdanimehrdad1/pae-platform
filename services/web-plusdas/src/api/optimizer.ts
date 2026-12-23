import type {
  BacktestRequest,
  BacktestResponse,
  FormulationRequest,
  LpFormulation,
  SizingChecklist,
  SizingFormulation,
  SizingProfilePreview,
  SizingProfilePreviewRequest,
  SizingStudy,
  SizingStudySummary,
  SizingStudyWriteRequest,
  Tariff,
  TariffSummary,
  TariffVersion,
  TariffWriteRequest,
  UrdbImportRequest,
} from './types/optimizer';
import { optimizerClient as api } from './client';

const study = (studyId: number) => `/sizing/studies/${studyId}`;
const tariff = (tariffId: number) => `/tariffs/${tariffId}`;

// The optimizer (same-origin /optimizer-api, forwarded to its /api): BESS sizing studies and the
// tariff library they bill against.
export const optimizerApi = {
  listStudies: () => api.get<SizingStudySummary[]>('/sizing/studies'),
  getStudy: (studyId: number) => api.get<SizingStudy>(study(studyId)),
  createStudy: (body: SizingStudyWriteRequest) => api.post<SizingStudy>('/sizing/studies', body),
  // Replacing the inputs clears the study's last result.
  replaceStudy: (studyId: number, body: SizingStudyWriteRequest) =>
    api.put<SizingStudy>(study(studyId), body),
  deleteStudy: (studyId: number) => api.delete(study(studyId)),
  getChecklist: (studyId: number) => api.get<SizingChecklist>(`${study(studyId)}/checklist`),
  // Reads the load profile (backend-ot's historian, as the logged-in user), sizes every
  // candidate and stores the result. Synchronous: a year of history takes some seconds.
  runStudy: (studyId: number) => api.post<SizingStudy>(`${study(studyId)}/run`, {}),
  // The load (and PV) a run would size against, summarised; for unsaved inputs too. Reads the
  // historian as the logged-in user, like a run.
  previewProfiles: (body: SizingProfilePreviewRequest) =>
    api.post<SizingProfilePreview>('/sizing/preview', body),

  listTariffs: () => api.get<TariffSummary[]>('/tariffs'),
  getTariff: (tariffId: number) => api.get<Tariff>(tariff(tariffId)),
  getTariffVersion: (tariffId: number, version: number) =>
    api.get<TariffVersion>(`${tariff(tariffId)}/versions/${version}`),
  createTariff: (body: TariffWriteRequest) => api.post<Tariff>('/tariffs', body),
  // A new version when the body changed; a rename otherwise.
  editTariff: (tariffId: number, body: TariffWriteRequest) => api.put<Tariff>(tariff(tariffId), body),
  // `rate` is intelli-gateway's UtilityRate exactly as utilityRatesApi.get returned it.
  importUrdbTariff: (body: UrdbImportRequest) => api.post<Tariff>('/tariffs/urdb', body),
  // A new version only when the rate (or the rate replacing it) changed.
  refreshUrdbTariff: (tariffId: number, body: UrdbImportRequest) =>
    api.post<Tariff>(`${tariff(tariffId)}/urdb`, body),
  // 409 while a study uses it.
  deleteTariff: (tariffId: number) => api.delete(tariff(tariffId)),

  // The EMS scheduler replayed on history (load, PV and tariff as a study gives them): every
  // policy's bill against no battery and perfect hindsight. Synchronous: a month takes ~10 s.
  backtest: (body: BacktestRequest) => api.post<BacktestResponse>('/scheduling/backtest', body),
  // The LP one re-plan of a backtest's on-site run solved, written out with its numbers.
  formulation: (body: FormulationRequest) => api.post<LpFormulation>('/scheduling/formulation', body),
  // A sizing study's last run written out: sizes tried, dispatch rules, selection rule.
  studyFormulation: (studyId: number) => api.get<SizingFormulation>(`${study(studyId)}/formulation`),
};
