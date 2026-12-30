import { useMemo, useRef, useState } from "react";
import { Loader2, RotateCcw, Smartphone } from "lucide-react";
import { CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip as RechartsTooltip, XAxis, YAxis } from "recharts";
import { Button } from "@/components/ui/button";
import { useTheme } from "@/shared/hooks/useTheme";
import { useBreakpoint } from "@/shared/hooks/useBreakpoint";
import { isForecastSelection } from "@/shared/lib/discretePoints";
import type { ChartRow, TimeWindow } from "../types";
import { useDragZoom } from "../hooks/useDragZoom";
import { useTrendSeries } from "../hooks/useTrendSeries";
import { assignAxes, axisWidth, UNIT_AXIS_COLORS, valueRange, type AxisScale } from "../lib/axes";
import { formatPhoneTick, formatTimestamp } from "../lib/chartTime";
import type { DiscreteModeId } from "../lib/discreteModes";
import { describeDiscreteSeries, type DiscreteSeries } from "../lib/discreteSeries";
import { DASH_ARRAY, resolveSeriesStyles, type SeriesStyle } from "@/shared/lib/seriesStyles";
import { PRESET_MS } from "../lib/timeWindows";
import { AxisGroupedLegend } from "./AxisGroupedLegend";
import { AxisScaleToggle } from "./AxisScaleToggle";
import { DiscreteModeToggle } from "./discrete/DiscreteModeToggle";
import { StateLanes } from "./discrete/StateLanes";
import { buildStepLayout, renderStepSeries, STATE_AXIS_WIDTH } from "./discrete/stepSeries";
import { SeriesStylePopover } from "@/shared/components/SeriesStylePopover";
import { TrendTooltip } from "./TrendTooltip";

// The right margin keeps the last time tick from being clipped; on phones the ticks are short.
const CHART_MARGIN = { top: 5, right: 40, left: 0, bottom: 5 };
const PHONE_CHART_MARGIN = { ...CHART_MARGIN, right: 16 };

export function TrendChart({ selectedPoints, timeWindow, timeZone, autoRefresh, forecastAheadHours, scale, onScaleChange, styles, onStylesChange, pointLabels, siteId, discreteMode, onDiscreteModeChange, onRevealPoint, onLatestReading }: {
  selectedPoints: string[];
  timeWindow: TimeWindow;
  timeZone: string;
  autoRefresh: boolean;
  /** How far past now a preset window's PV forecast reaches (0 = up to now). */
  forecastAheadHours: number;
  /** How the analog lines share vertical axes; saved on the trend. */
  scale: AxisScale;
  onScaleChange: (scale: AxisScale) => void;
  /** What the user changed in each line's colour, style and width; saved on the trend. */
  styles: Record<string, SeriesStyle> | undefined;
  onStylesChange: (styles: Record<string, SeriesStyle> | undefined) => void;
  pointLabels: Record<string, string>;
  siteId: string | null;
  discreteMode: DiscreteModeId;
  onDiscreteModeChange: (mode: DiscreteModeId) => void;
  // A series name was clicked: show that selection in the Trends panel.
  onRevealPoint: (selectionId: string) => void;
  /** The newest device reading of the trend's window (null: none), after every fetch. */
  onLatestReading: (timestamp: number | null) => void;
}) {
  const [zoomRange, setZoomRange] = useState<{ start: number; end: number } | null>(null);
  // The window the chart shows is fetched: zooming in refetches, so a zoom of 24 hours or less gets
  // every reading again (see sampling/README.md).
  const viewWindow: TimeWindow = zoomRange
    ? { startTime: new Date(zoomRange.start).toISOString(), endTime: new Date(zoomRange.end).toISOString() }
    : timeWindow;
  const { data, lines, functionSeries, shownPoints, isLoading, isFetching, isError, pointsById, unitOf } = useTrendSeries(
    siteId, selectedPoints, viewWindow, { autoRefresh, forecastAheadHours }, { reportsLatest: !zoomRange, onLatestReading },
  );
  const spanMs = 'preset' in timeWindow
    ? PRESET_MS[timeWindow.preset]
    : new Date(timeWindow.endTime).getTime() - new Date(timeWindow.startTime).getTime();
  const chartContainerRef = useRef<HTMLDivElement>(null);

  const chartData: ChartRow[] = data;
  // Default colours by unit (what each line measures), so they come from backend-ot's metadata.
  const styleByKey = resolveSeriesStyles(selectedPoints, styles, unitOf);
  const colorByKey = new Map([...styleByKey].map(([key, style]) => [key, style.color]));
  // The shown points are always among the selected ones (useHistorianSeries), so each has a style.
  const styleOf = (key: string) => styleByKey.get(key)!;

  // Enum points and bitfield bits are drawn by the chosen discrete renderer; the rest are analog lines.
  const discreteSeries = shownPoints
    .map(key => describeDiscreteSeries(key, pointsById, chartData, { name: pointLabels[key] ?? key, ...styleOf(key) }, functionSeries))
    .filter((series): series is DiscreteSeries => series !== null);
  const discreteKeys = new Set(discreteSeries.map(series => series.key));
  const analogKeys = shownPoints.filter(key => !discreteKeys.has(key));
  const showLanes = discreteMode === 'lanes' && discreteSeries.length > 0;
  const stepLayout = discreteMode === 'steps' && discreteSeries.length > 0 ? buildStepLayout(discreteSeries) : null;
  const showLineChart = analogKeys.length > 0 || stepLayout !== null;

  const dataStart = chartData.length ? chartData[0].timestamp : 0;
  const dataEnd = chartData.length ? chartData[chartData.length - 1].timestamp : 1;
  const domain: [number, number] = zoomRange ? [zoomRange.start, zoomRange.end] : [dataStart, dataEnd];
  const zoomedRows = zoomRange ? chartData.filter(row => row.timestamp >= zoomRange.start && row.timestamp <= zoomRange.end) : chartData;
  const displayData = stepLayout ? stepLayout.addPlotValues(zoomedRows) : zoomedRows;
  const formatTime = (timestamp: number) => formatTimestamp(timestamp, spanMs, timeZone);
  // Phones: a chart as wide as it is shaped (not as tall as the screen), short time ticks, a slim margin.
  const isPhone = useBreakpoint() === "phone";
  const chartMargin = isPhone ? PHONE_CHART_MARGIN : CHART_MARGIN;
  const formatTick = isPhone ? (timestamp: number) => formatPhoneTick(timestamp, spanMs, timeZone) : formatTime;

  // Each analog line's axis: per unit by default, so a 1-10 signal isn't flattened by a 1000-5000 one.
  const { theme } = useTheme();
  const { axes, axisOf } = assignAxes(
    analogKeys.map(key => ({ key, unit: unitOf(key), label: pointLabels[key] ?? key, color: colorByKey.get(key) })),
    scale,
    UNIT_AXIS_COLORS[theme],
  );
  // Each axis as wide as its numbers (and its label), so the label sits next to its ticks.
  // Memoised on what the widths depend on (the lines and each axis's keys and label), not on the
  // axes themselves, which are new every render: a 24-hour line is up to ~8.6k samples (10 s
  // polling), and dragging to zoom re-renders on every mouse move.
  const axisLayoutsJson = JSON.stringify(axes.map(axis => ({ id: axis.id, keys: axis.keys, hasLabel: axis.label !== "" })));
  const widthOf = useMemo(() => {
    const axisLayouts: { id: string; keys: string[]; hasLabel: boolean }[] = JSON.parse(axisLayoutsJson);
    return new Map(axisLayouts.map(layout => [layout.id, axisWidth(valueRange(lines, layout.keys), layout.hasLabel)]));
  }, [lines, axisLayoutsJson]);
  const sideWidth = (side: "left" | "right") =>
    axes.filter(axis => axis.side === side).reduce((total, axis) => total + (widthOf.get(axis.id) ?? 0), 0);

  // Horizontal extent of the plot area, so the lanes line up with the chart and drag maps to time.
  const plotLeft = chartMargin.left + sideWidth("left");
  const plotRight = chartMargin.right + sideWidth("right") + (stepLayout ? STATE_AXIS_WIDTH : 0);

  const timestampAt = (x: number, containerWidth: number): number => {
    if (!chartData.length) return 0;
    const plotWidth = Math.max(containerWidth - plotLeft - plotRight, 1);
    const fraction = Math.max(0, Math.min((x - plotLeft) / plotWidth, 1));
    return domain[0] + fraction * (domain[1] - domain[0]);
  };
  const { handlers: dragHandlers, selectionRect } = useDragZoom({ containerRef: chartContainerRef, timestampAt, onZoom: setZoomRange });

  if (isLoading) return <div className="h-[28rem] flex items-center justify-center"><div className="text-muted-foreground">Loading trend data...</div></div>;
  if (isError) return <div className="h-[28rem] flex items-center justify-center"><div className="text-destructive text-sm">Failed to load trend data</div></div>;
  if (!isLoading && data.length === 0 && selectedPoints.length > 0) return <div className="h-[28rem] flex items-center justify-center"><div className="text-muted-foreground text-sm">No data available in the selected time range</div></div>;

  return (
    <div className="space-y-2">
      {selectedPoints.length > 0 && (
        <div className="flex items-center justify-end gap-4">
          {isFetching && (
            <span role="status" className="mr-auto flex items-center gap-1.5 text-xs text-muted-foreground">
              <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden="true" />Updating...
            </span>
          )}
          <SeriesStylePopover keys={selectedPoints} labels={pointLabels} resolved={styleByKey} styles={styles} onChange={onStylesChange} />
          {analogKeys.length > 1 && <AxisScaleToggle scale={scale} onChange={onScaleChange} />}
          {discreteSeries.length > 0 && <DiscreteModeToggle mode={discreteMode} onChange={onDiscreteModeChange} />}
          {zoomRange && (
            <Button variant="outline" size="sm" onClick={() => setZoomRange(null)} className="gap-2">
              <RotateCcw className="w-4 h-4" />Reset Zoom
            </Button>
          )}
        </div>
      )}
      <div ref={chartContainerRef} className="relative cursor-crosshair select-none space-y-3" {...dragHandlers}>
        {selectionRect && (
          <div
            className="absolute bg-primary/20 border-2 border-primary pointer-events-none z-10"
            style={{ left: `${selectionRect.left}px`, width: `${selectionRect.width}px`, top: `${selectionRect.top}px`, height: `${selectionRect.height}px` }}
          />
        )}
        {showLineChart && (
          <div className={showLanes
            ? "w-full aspect-[16/10] max-h-[55dvh] md:aspect-auto md:max-h-none md:h-[min(22rem,55dvh)]"
            : "w-full aspect-[4/3] max-h-[70dvh] md:aspect-auto md:max-h-none md:h-[min(28rem,70dvh)]"}>
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={displayData} margin={chartMargin}>
                <CartesianGrid strokeDasharray="3 3" className="opacity-30" />
                <XAxis dataKey="timestamp" type="number" scale="time" domain={domain} allowDataOverflow tick={{ fontSize: 11 }} tickFormatter={formatTick} minTickGap={24} />
                {axes.length === 0 && <YAxis width={0} hide />}
                {axes.map(axis => (
                  <YAxis
                    key={axis.id}
                    yAxisId={axis.id}
                    orientation={axis.side}
                    width={widthOf.get(axis.id)}
                    stroke={axis.color}
                    tick={{ fontSize: isPhone ? 11 : 12, fill: axis.color }}
                    label={axis.label ? {
                      value: axis.label, angle: -90, fontSize: 11, fill: axis.color,
                      // offset 8: the rotated label's middle, half of its strip, so the outer one isn't clipped
                      position: axis.side === "left" ? "insideLeft" : "insideRight", offset: 8, style: { textAnchor: "middle" },
                    } : undefined}
                  />
                ))}
                <RechartsTooltip
                  content={<TrendTooltip lines={lines} analogKeys={analogKeys} pointLabels={pointLabels} colorByKey={colorByKey} formatTime={formatTime} stepLayout={stepLayout} />}
                />
                {scale === "per-unit" ? (
                  <Legend
                    content={(
                      <AxisGroupedLegend
                        axes={axes}
                        axisOf={axisOf}
                        onSelect={dataKey => onRevealPoint(stepLayout?.selectionKey(dataKey) ?? dataKey)}
                        styleOf={dataKey => styleByKey.get(stepLayout?.selectionKey(dataKey) ?? dataKey)}
                      />
                    )}
                  />
                ) : (
                  <Legend
                    wrapperStyle={{ paddingTop: '20px', cursor: 'pointer' }}
                    iconType="plainline"
                    formatter={(value) => <span title="Show in Trends panel">{value.includes(' - ') ? value.replace(' - ', '-') : value}</span>}
                    onClick={(entry) => { const key = stepLayout?.selectionKey(entry.dataKey) ?? entry.dataKey; if (typeof key === 'string') onRevealPoint(key); }}
                  />
                )}
                {analogKeys.map(point => {
                  // Each line draws its own samples (every reading up to 24 hours, plot values beyond),
                  // breaking only at its own gap markers. Linear and unanimated: up to ~8.6k points a line.
                  // A PV forecast value is the mean of its 15-minute interval: drawn as a step (dashed
                  // by default), so it never blends into (or resamples) the seconds-level points next to it.
                  const isForecast = isForecastSelection(point);
                  const style = styleOf(point);
                  return (
                    <Line key={point} yAxisId={axisOf.get(point)} data={lines[point]} type={isForecast ? "stepAfter" : "linear"} isAnimationActive={false} dataKey={point} stroke={style.color} strokeWidth={style.width} strokeDasharray={DASH_ARRAY[style.dash]} dot={false} name={pointLabels[point] ?? point} />
                  );
                })}
                {stepLayout && renderStepSeries(stepLayout)}
              </LineChart>
            </ResponsiveContainer>
          </div>
        )}
        {showLanes && (
          <StateLanes
            series={discreteSeries}
            rows={chartData}
            domain={domain}
            plotLeft={plotLeft}
            plotRight={plotRight}
            formatTime={formatTime}
            showTimeAxis={!showLineChart}
            onLaneNameClick={onRevealPoint}
          />
        )}
      </div>
      {(showLineChart || showLanes) && (
        <p className="hidden items-center gap-1.5 text-xs text-muted-foreground [@media(max-width:767px)_and_(orientation:portrait)]:flex">
          <Smartphone className="h-3.5 w-3.5 rotate-90" aria-hidden="true" />
          Turn your phone sideways for a wider chart.
        </p>
      )}
    </div>
  );
}
