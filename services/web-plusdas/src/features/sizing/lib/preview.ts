// Shaping the optimizer's profile preview ("Show my data") for the charts. Pure: no React.
import type { SizingPreviewDay, SizingProfilePreview } from '@/api/types/optimizer';

export interface PreviewHourRow {
  hour: string; // "07:00"
  load: number;
  pv?: number;
}

export interface PreviewSlotRow {
  time: string; // HH:MM in the study's time zone
  load: number;
  pv?: number;
}

export interface PreviewMonthRow {
  month: string; // "Jan 25"
  load: number; // MWh
  peak: number; // kW
  pv?: number; // MWh
}

/** "Jan 1, 2025 – Dec 31, 2025" in the study's zone; the end is exclusive, so its last slot. */
export function dataRange(preview: SizingProfilePreview): string {
  const date = (moment: number) => new Date(moment).toLocaleDateString('en-US', { timeZone: preview.timezone, month: 'short', day: 'numeric', year: 'numeric' });
  const lastSlot = new Date(preview.end).getTime() - 15 * 60 * 1000;
  return `${date(new Date(preview.start).getTime())} – ${date(lastSlot)}`;
}

export function averageDayRows(day: SizingPreviewDay): PreviewHourRow[] {
  return day.load_kw.map((load, hour) => ({
    hour: `${String(hour).padStart(2, '0')}:00`,
    load,
    ...(day.pv_kw ? { pv: day.pv_kw[hour] } : {}),
  }));
}

export function peakDayRows(preview: SizingProfilePreview): PreviewSlotRow[] {
  const clock = new Intl.DateTimeFormat('en-GB', { timeZone: preview.timezone, hour: '2-digit', minute: '2-digit', hourCycle: 'h23' });
  const day = preview.peak_day;
  return day.times.map((time, index) => ({
    time: clock.format(new Date(time)),
    load: day.load_kw[index],
    ...(day.pv_kw ? { pv: day.pv_kw[index] } : {}),
  }));
}

export function monthRows(preview: SizingProfilePreview): PreviewMonthRow[] {
  return preview.months.map(month => ({
    month: new Date(`${month.month}-15T12:00:00Z`).toLocaleDateString('en-US', { month: 'short', year: '2-digit', timeZone: 'UTC' }),
    load: month.load_kwh / 1000,
    peak: month.load_peak_kw,
    ...(month.pv_kwh !== null ? { pv: month.pv_kwh / 1000 } : {}),
  }));
}
