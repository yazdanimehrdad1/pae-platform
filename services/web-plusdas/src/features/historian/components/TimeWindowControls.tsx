import { ZoomIn } from "lucide-react";
import type { TimeRange } from "@/api/types/historian";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { TimeZoneToggle } from "@/shared/components/TimeZoneToggle";
import type { useDisplayTimeZone } from "@/shared/hooks/useDisplayTimeZone";
import { fromZonedInput, toZonedInput } from "@/shared/lib/zonedTime";
import { FORECAST_AHEAD_HOURS, type ForecastAheadHours } from "../lib/timeWindows";
import { AutoRefreshToggle } from "./AutoRefreshToggle";
import { RefreshReadingsButton } from "./RefreshReadingsButton";

const PRESET_LABELS: [TimeRange | 'custom', string][] = [
  ['1H', 'Last 1H'], ['6H', 'Last 6H'], ['12H', 'Last 12H'],
  ['1D', 'Last 1D'], ['2D', 'Last 2D'], ['3D', 'Last 3D'],
  ['1W', 'Last Week'], ['1M', 'Last Month'], ['3M', 'Last 3 Months'],
  ['custom', 'Custom range'],
];

type DisplayTimeZone = ReturnType<typeof useDisplayTimeZone>;

// What every chart of the page shows: the time range (a preset or a custom range, typed in the
// display zone and kept as UTC instants), refresh, how far ahead the PV forecast runs, and the zone.
export function TimeWindowControls({
  siteId, timeRange, onTimeRangeChange, customStart, customEnd, onCustomStartChange, onCustomEndChange,
  autoRefresh, onAutoRefreshChange, forecastAhead, onForecastAheadChange, displayTimeZone,
}: {
  siteId: string | null;
  timeRange: TimeRange | 'custom';
  onTimeRangeChange: (range: TimeRange | 'custom') => void;
  customStart: string;
  customEnd: string;
  onCustomStartChange: (instant: string) => void;
  onCustomEndChange: (instant: string) => void;
  autoRefresh: boolean;
  onAutoRefreshChange: (enabled: boolean) => void;
  forecastAhead: ForecastAheadHours;
  onForecastAheadChange: (hours: ForecastAheadHours) => void;
  displayTimeZone: DisplayTimeZone;
}) {
  const { timeZone, display, setDisplay, siteTimeZone } = displayTimeZone;
  return (
    <div className="flex items-center justify-end">
      <div className="flex flex-col items-start gap-2 sm:items-end">
        <div className="flex flex-wrap items-center gap-2">
          <Label htmlFor="time-range">Time Range</Label>
          <Select value={timeRange} onValueChange={(value) => onTimeRangeChange(value as TimeRange | 'custom')}>
            <SelectTrigger className="w-[160px]" id="time-range"><SelectValue /></SelectTrigger>
            <SelectContent>
              {PRESET_LABELS.map(([value, label]) => (
                <SelectItem key={value} value={value}>{label}</SelectItem>
              ))}
            </SelectContent>
          </Select>
          <RefreshReadingsButton siteId={siteId} />
          <AutoRefreshToggle enabled={autoRefresh} onChange={onAutoRefreshChange} />
        </div>
        {timeRange === 'custom' && (
          <div className="flex flex-wrap items-center gap-2">
            <Input type="datetime-local" aria-label={`From (${timeZone})`} value={toZonedInput(customStart, timeZone)} onChange={event => event.target.value && onCustomStartChange(fromZonedInput(event.target.value, timeZone))} className="w-[180px]" />
            <span className="text-muted-foreground text-sm">to</span>
            <Input type="datetime-local" aria-label={`To (${timeZone})`} value={toZonedInput(customEnd, timeZone)} onChange={event => event.target.value && onCustomEndChange(fromZonedInput(event.target.value, timeZone))} className="w-[180px]" />
          </div>
        )}
        <div className="text-xs text-muted-foreground flex items-center gap-1 [@media(hover:none)]:hidden">
          <ZoomIn className="w-3 h-3" /><span>Drag to zoom</span>
        </div>
        <div className="flex items-center gap-2">
          <Label htmlFor="forecast-ahead" className="text-xs text-muted-foreground">Forecast ahead</Label>
          <Select value={String(forecastAhead)} onValueChange={value => onForecastAheadChange(Number(value) as ForecastAheadHours)}>
            <SelectTrigger id="forecast-ahead" className="h-8 w-[90px] text-sm"><SelectValue /></SelectTrigger>
            <SelectContent>
              {FORECAST_AHEAD_HOURS.map(hours => (
                <SelectItem key={hours} value={String(hours)}>{hours === 0 ? "None" : `+${hours} h`}</SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
        <TimeZoneToggle siteTimeZone={siteTimeZone} display={display} onDisplayChange={setDisplay} />
      </div>
    </div>
  );
}
