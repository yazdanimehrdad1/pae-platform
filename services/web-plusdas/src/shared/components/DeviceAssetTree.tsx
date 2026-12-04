import { useState, useEffect, useRef, type ReactNode } from "react";
import { useQuery } from "@tanstack/react-query";
import { ChevronRight, ChevronDown, Folder, FolderOpen, X } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import { devicesApi } from "@/api/devices";
import { loadForecastApi } from "@/api/loadForecast";
import { siteFunctionsApi } from "@/api/siteFunctions";
import { POINT_GROUP_ORDER, type DevicePointsEntry, type PointGroup } from "@/api/types/devices";
import type { DevicePoint } from "@/api/types/devicePoints";
import type { SiteEndpointInfo } from "@/api/types/siteFunctions";
import { DEVICE_FORECAST_VARIABLES, SITE_FORECAST_VARIABLES } from "@/api/types/forecast";
import { LOAD_FORECAST_VARIABLES } from "@/api/types/loadForecast";
import { toast } from "@/shared/hooks/use-toast";
import {
  bitSelectionId, forecastSelectionId, functionSelectionId, isBitfieldPoint, isEnumPoint, loadForecastSelectionId,
  parseForecastSelectionId, parseFunctionSelectionId, parseLoadForecastSelectionId, parseSelectionId, sortedBits,
} from "@/shared/lib/discretePoints";

const POINT_GROUP_LABELS: Record<PointGroup, string> = {
  standardized: "Standardized",
  virtual: "Virtual",
  native: "Native",
};

const SITE_FUNCTIONS_NODE = "site-functions";
const deviceFunctionsNode = (deviceId: number) => `${deviceId}:functions`;
// Site-level data (the same folder on every site): the PV forecast, site total and per PV device,
// and the site load forecast.
const SITE_LEVEL_NODE = "site_level";
const PV_FORECAST_NODE = "site_level:pv-forecast";
const LOAD_FORECAST_NODE = "site_level:load-forecast";

function loadForecastLabel(variable: string): string {
  return `Forecast · ${LOAD_FORECAST_VARIABLES[variable as keyof typeof LOAD_FORECAST_VARIABLES] ?? variable}`;
}

function forecastLabel(variable: string, deviceName?: string): string {
  if (deviceName === undefined) {
    return `Forecast · ${SITE_FORECAST_VARIABLES[variable as keyof typeof SITE_FORECAST_VARIABLES] ?? variable}`;
  }
  return `Forecast · ${deviceName} · ${DEVICE_FORECAST_VARIABLES[variable as keyof typeof DEVICE_FORECAST_VARIABLES] ?? variable}`;
}

// The site's series functions to list in one place: under the site (deviceType null) the site and
// common ones; under a device the device ones with no device_types or listing that device's type.
function functionsFor(functions: SiteEndpointInfo[], deviceType: string | null): SiteEndpointInfo[] {
  return functions.filter(endpoint => {
    if (endpoint.output !== "series") return false;
    if (deviceType === null) return endpoint.kind !== "device";
    const deviceTypes: string[] = endpoint.device_types ?? [];
    return endpoint.kind === "device" && (deviceTypes.length === 0 || deviceTypes.includes(deviceType));
  });
}

// Display name of a selection: "device-point", or "device-point · bit label" for one bit of a bitfield.
// A function's series is "function" (site) or "device-function" (device).
function resolveSelectionLabels(devices: DevicePointsEntry[], selectionIds: string[]): Record<string, string> {
  const pointsById = new Map<string, { point: DevicePoint; deviceName: string }>();
  devices.forEach(device => device.points.forEach(point => pointsById.set(String(point.id), { point, deviceName: device.deviceName })));
  const resolved: Record<string, string> = {};
  selectionIds.forEach(selectionId => {
    const loadForecast = parseLoadForecastSelectionId(selectionId);
    if (loadForecast) { resolved[selectionId] = loadForecastLabel(loadForecast.variable); return; }
    const forecast = parseForecastSelectionId(selectionId);
    if (forecast) {
      if (forecast.deviceId === undefined) { resolved[selectionId] = forecastLabel(forecast.variable); return; }
      const deviceName = devices.find(device => String(device.deviceId) === forecast.deviceId)?.deviceName;
      if (deviceName) resolved[selectionId] = forecastLabel(forecast.variable, deviceName);
      return;
    }
    const fn = parseFunctionSelectionId(selectionId);
    if (fn) {
      const deviceName = devices.find(device => String(device.deviceId) === fn.deviceId)?.deviceName;
      if (fn.deviceId !== undefined && !deviceName) return;
      const label = deviceName ? `${deviceName}-${fn.name}` : fn.name;
      resolved[selectionId] = fn.seriesIndex > 0 ? `${label} #${fn.seriesIndex}` : label;
      return;
    }
    const { pointId, bit } = parseSelectionId(selectionId);
    const entry = pointsById.get(pointId);
    if (!entry) return;
    const pointLabel = `${entry.deviceName}-${entry.point.name}`;
    if (bit === undefined) { resolved[selectionId] = pointLabel; return; }
    const bitLabel = sortedBits(entry.point.bitfield_detail).find(definition => definition.bit === bit)?.label ?? `bit ${bit}`;
    resolved[selectionId] = `${pointLabel} · ${bitLabel}`;
  });
  return resolved;
}

function TypeBadge({ label }: { label: string }) {
  return <span className="ml-2 rounded border border-border px-1 text-[10px] uppercase tracking-wide text-muted-foreground">{label}</span>;
}

// The tree nodes to expand so a selection's row is visible: device, category folder, and for a
// bit, its bitfield point. Null when the point isn't on this site.
function nodePathTo(devices: DevicePointsEntry[], selectionId: string): string[] | null {
  if (parseLoadForecastSelectionId(selectionId)) return [SITE_LEVEL_NODE, LOAD_FORECAST_NODE];
  const forecast = parseForecastSelectionId(selectionId);
  if (forecast) {
    return [SITE_LEVEL_NODE, PV_FORECAST_NODE];
  }
  const fn = parseFunctionSelectionId(selectionId);
  if (fn) {
    if (fn.deviceId === undefined) return [SITE_FUNCTIONS_NODE];
    const device = devices.find(candidate => String(candidate.deviceId) === fn.deviceId);
    return device ? [device.deviceName, deviceFunctionsNode(device.deviceId)] : null;
  }
  const { pointId, bit } = parseSelectionId(selectionId);
  for (const device of devices) {
    const group = POINT_GROUP_ORDER.find(candidate => device.groups[candidate].some(point => String(point.id) === pointId));
    if (!group) continue;
    const path = [device.deviceName, `${device.deviceId}:${group}`];
    if (bit !== undefined) path.push(`point:${pointId}`);
    return path;
  }
  return null;
}

// Ask the tree to show one selection: expand down to it, scroll to it, highlight it briefly.
// A new `requestId` repeats the reveal for the same selection.
export interface RevealRequest {
  selectionId: string;
  requestId: number;
}

const REVEAL_HIGHLIGHT_MS = 2000;

export function DeviceAssetTree({ siteId, siteName, selectedPoints, onSelect, onResolveLabels, pointIdsToResolve, maxPoints = 5, expandBitfields = false, includeFunctions = false, includeForecast = false, pointFilter, revealRequest }: {
  siteId: string | null;
  siteName: string;
  selectedPoints: string[];
  onSelect: (points: string[], labels: Record<string, string>) => void;
  onResolveLabels?: (labels: Record<string, string>) => void;
  pointIdsToResolve?: string[];
  maxPoints?: number;
  // List each labelled bit of a bitfield point as its own selectable row ("12:bit3").
  expandBitfields?: boolean;
  // Also list the series functions of the site's profile: site ones in a "Site functions" folder,
  // device ones in a "Functions" folder of each device they apply to.
  includeFunctions?: boolean;
  // Also list the PV forecast (intelli-gateway) in a "site_level" folder: the site total and
  // weather, and one subfolder per PV device with a PV array.
  includeForecast?: boolean;
  // Only the points this accepts are listed (e.g. a dashboard panel that takes only measured
  // points); every point when omitted. Folders left empty are hidden.
  pointFilter?: (point: DevicePoint) => boolean;
  revealRequest?: RevealRequest | null;
}) {
  const [siteExpanded, setSiteExpanded] = useState(true);
  const [expandedNodes, setExpandedNodes] = useState<Set<string>>(new Set());
  const [revealed, setRevealed] = useState<RevealRequest | null>(null);
  const treeRef = useRef<HTMLDivElement>(null);

  const { data: devices = [], isLoading, isError } = useQuery({
    queryKey: ['site-devices-with-points', siteId],
    queryFn: () => devicesApi.getBySiteWithPoints(siteId!),
    enabled: !!siteId,
  });

  const { data: functions = [] } = useQuery({
    queryKey: ['site-functions', siteId],
    queryFn: async () => (await siteFunctionsApi.list(siteId!)).endpoints ?? [],
    enabled: !!siteId && includeFunctions,
  });
  const siteFunctions = functionsFor(functions, null);

  const { data: pvArrays = [] } = useQuery({
    queryKey: ['site-pv-arrays', siteId],
    queryFn: () => devicesApi.getSitePvArrays(siteId!),
    enabled: !!siteId && includeForecast,
  });

  // The site has a load forecast once an admin chose its source point (404 = none).
  const { data: loadSource = null } = useQuery({
    queryKey: ['load-forecast-source', siteId],
    queryFn: () => loadForecastApi.getSource(siteId!).catch(() => null),
    enabled: !!siteId && includeForecast,
  });
  const siteLevelFolders = (pvArrays.length > 0 ? 1 : 0) + (loadSource ? 1 : 0);

  useEffect(() => {
    if (!revealRequest || devices.length === 0) return;
    const path = nodePathTo(devices, revealRequest.selectionId);
    if (!path) return;
    setSiteExpanded(true);
    setExpandedNodes(prev => new Set([...prev, ...path]));
    setRevealed(revealRequest);
  }, [revealRequest, devices]);

  // Runs after the expanded rows have rendered.
  useEffect(() => {
    if (!revealed) return;
    const row = treeRef.current?.querySelector(`[data-selection-id="${revealed.selectionId}"]`);
    row?.scrollIntoView?.({ block: "center", behavior: "smooth" });
    const timer = setTimeout(() => setRevealed(null), REVEAL_HIGHLIGHT_MS);
    return () => clearTimeout(timer);
  }, [revealed]);

  const idsToResolveRef = useRef(pointIdsToResolve ?? selectedPoints);
  idsToResolveRef.current = pointIdsToResolve ?? selectedPoints;

  useEffect(() => {
    if (devices.length === 0) return;
    const resolved = resolveSelectionLabels(devices, idsToResolveRef.current);
    if (Object.keys(resolved).length > 0) onResolveLabels?.(resolved);
    // Depends only on `devices`: hydrate labels whenever the points catalog loads/changes,
    // not on every selection change (selection is read via a ref to avoid that loop).
    // Function labels need only the device names, so `functions` isn't a dependency.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [devices]);

  const toggleNode = (nodeId: string) => {
    setExpandedNodes(prev => {
      const next = new Set(prev);
      if (next.has(nodeId)) next.delete(nodeId); else next.add(nodeId);
      return next;
    });
  };

  const warnLimit = () => toast({
    title: "Point limit reached",
    description: `A trend can hold up to ${maxPoints} points. Remove one to add another.`,
    variant: "destructive",
  });

  // Adds or removes a set of selections together (one point, or every bit of a bitfield).
  const toggleSelections = (selectionIds: string[]) => {
    const allSelected = selectionIds.every(id => selectedPoints.includes(id));
    if (allSelected) {
      onSelect(selectedPoints.filter(id => !selectionIds.includes(id)), {});
      return;
    }
    const toAdd = selectionIds.filter(id => !selectedPoints.includes(id));
    if (selectedPoints.length + toAdd.length > maxPoints) { warnLimit(); return; }
    onSelect([...selectedPoints, ...toAdd], resolveSelectionLabels(devices, toAdd));
  };

  // Every selectable row has the same layout: an expander slot (a chevron, or an empty spacer of the
  // same width), then the checkbox and the name, so points, enums and bitfields line up.
  const renderSelectableRow = (selectionId: string, label: string, indent: number, options: {
    badge?: string;
    hint?: string;
    title?: string;
    expander?: { isExpanded: boolean; onToggle: () => void; label: string };
  } = {}) => {
    const isSelected = selectedPoints.includes(selectionId);
    const { badge, hint, title, expander } = options;
    return (
      <div
        key={selectionId}
        data-selection-id={selectionId}
        title={title}
        className={`flex items-center py-1 px-2 hover:bg-muted/50 rounded cursor-pointer transition-shadow ${isSelected ? 'bg-primary/5' : ''} ${revealed?.selectionId === selectionId ? 'ring-2 ring-primary' : ''}`}
        style={{ paddingLeft: `${indent}px` }}
        onClick={() => toggleSelections([selectionId])}
      >
        {expander ? (
          <button
            type="button"
            className="mr-1 flex h-4 w-4 shrink-0 items-center justify-center rounded hover:bg-muted"
            aria-label={expander.label}
            aria-expanded={expander.isExpanded}
            onClick={event => { event.stopPropagation(); expander.onToggle(); }}
          >
            {expander.isExpanded ? <ChevronDown className="w-4 h-4" /> : <ChevronRight className="w-4 h-4" />}
          </button>
        ) : (
          <span className="mr-1 h-4 w-4 shrink-0" aria-hidden />
        )}
        <div className="mr-3 pointer-events-none">
          <Checkbox checked={isSelected} onCheckedChange={() => {}} />
        </div>
        <span className="text-sm">{label}</span>
        {badge && <TypeBadge label={badge} />}
        {hint && <span className="ml-2 text-xs text-muted-foreground">{hint}</span>}
      </div>
    );
  };

  // The point's own checkbox trends its raw value; its chevron opens a subtree of its bits.
  const renderBitfieldPoint = (point: DevicePoint, indent: number) => {
    const bitNodeId = `point:${point.id}`;
    const isExpanded = expandedNodes.has(bitNodeId);
    const bits = sortedBits(point.bitfield_detail);
    const selectedBitCount = bits.filter(definition => selectedPoints.includes(bitSelectionId(point.id, definition.bit))).length;
    return (
      <div key={point.id}>
        {renderSelectableRow(String(point.id), point.name, indent, {
          badge: "bits",
          hint: !isExpanded && selectedBitCount > 0 ? `${selectedBitCount} bit${selectedBitCount > 1 ? 's' : ''} selected` : undefined,
          expander: { isExpanded, onToggle: () => toggleNode(bitNodeId), label: `Bits of ${point.name}` },
        })}
        {isExpanded && bits.map(definition =>
          renderSelectableRow(bitSelectionId(point.id, definition.bit), `${definition.bit} · ${definition.label}`, indent + 20),
        )}
      </div>
    );
  };

  // A collapsible folder row with a count; its children render only while it is open.
  const renderFolder = (nodeId: string, label: string, count: number, indent: number, testId: string, renderChildren: () => ReactNode, showIcon = true) => {
    const isExpanded = expandedNodes.has(nodeId);
    return (
      <div key={nodeId} data-testid={testId}>
        <div
          className="flex items-center py-1 px-2 hover:bg-muted/50 rounded cursor-pointer"
          style={{ paddingLeft: `${indent}px` }}
          onClick={() => toggleNode(nodeId)}
        >
          {isExpanded ? <ChevronDown className="w-4 h-4 mr-1" /> : <ChevronRight className="w-4 h-4 mr-1" />}
          {showIcon && (isExpanded ? <FolderOpen className="w-4 h-4 mr-2 text-muted-foreground" /> : <Folder className="w-4 h-4 mr-2 text-muted-foreground" />)}
          <span className="text-sm">{label}</span>
          <span className="ml-2 text-xs text-muted-foreground">({count})</span>
        </div>
        {isExpanded && renderChildren()}
      </div>
    );
  };

  const renderForecast = (variable: string, label: string, indent: number, deviceId?: number) =>
    renderSelectableRow(forecastSelectionId(variable, deviceId), label, indent, {
      badge: "forecast", title: "PV forecast (intelli-gateway), 15-minute intervals",
    });

  // The site's AC power first, then each PV device's, then the weather.
  const [siteAcPower, ...siteWeather] = Object.entries(SITE_FORECAST_VARIABLES);
  const [deviceAcVariable, deviceAcLabel] = Object.entries(DEVICE_FORECAST_VARIABLES)[0];

  const renderFunction = (endpoint: SiteEndpointInfo, indent: number, deviceId?: number) =>
    renderSelectableRow(functionSelectionId(endpoint.name, deviceId), endpoint.name, indent, { badge: "fn", title: endpoint.summary });

  const listedPoints = (points: DevicePoint[]) => (pointFilter ? points.filter(pointFilter) : points);

  const renderPoint = (point: DevicePoint, indent: number) => {
    if (expandBitfields && isBitfieldPoint(point)) return renderBitfieldPoint(point, indent);
    const badge = isEnumPoint(point) ? "enum" : isBitfieldPoint(point) ? "bits" : undefined;
    return renderSelectableRow(String(point.id), point.name, indent, { badge });
  };

  if (isLoading) return <div className="p-3 text-sm text-muted-foreground">Loading devices...</div>;
  if (isError) return <div className="p-3 text-sm text-destructive">Failed to load devices</div>;

  return (
    <div ref={treeRef} className="rounded-md border border-border bg-card overflow-auto">
      <div className="flex items-center justify-between border-b border-border px-3 py-1.5">
        <span className="text-xs text-muted-foreground">{selectedPoints.length} / {maxPoints} selected</span>
        <Button
          variant="ghost"
          size="sm"
          className="h-7 gap-1 px-2 text-xs"
          disabled={selectedPoints.length === 0}
          onClick={() => onSelect([], {})}
        >
          <X className="w-3 h-3" />Clear selection
        </Button>
      </div>
      <div className="p-3 space-y-1">
        <div className="select-none">
          <div
            className="flex items-center py-1 px-2 hover:bg-muted/50 rounded cursor-pointer"
            onClick={() => setSiteExpanded(prev => !prev)}
          >
            {siteExpanded ? <ChevronDown className="w-4 h-4 mr-1" /> : <ChevronRight className="w-4 h-4 mr-1" />}
            <span className="text-sm font-semibold">{siteName}</span>
          </div>

          {siteExpanded && siteFunctions.length > 0 && renderFolder(
            SITE_FUNCTIONS_NODE, "Site functions", siteFunctions.length, 24, "site-functions",
            () => siteFunctions.map(endpoint => renderFunction(endpoint, 44)),
            false,
          )}

          {siteExpanded && includeForecast && siteLevelFolders > 0 && renderFolder(
            SITE_LEVEL_NODE, "site_level", siteLevelFolders, 24, "site-level",
            () => (
              <>
                {pvArrays.length > 0 && renderFolder(
                  PV_FORECAST_NODE, "PV forecast", 1 + pvArrays.length + siteWeather.length, 44, "pv-forecast",
                  () => (
                    <>
                      {renderForecast(siteAcPower[0], siteAcPower[1], 64)}
                      {pvArrays.map(array =>
                        renderForecast(deviceAcVariable, `${array.device_name} · ${deviceAcLabel}`, 64, array.device_id),
                      )}
                      {siteWeather.map(([variable, label]) => renderForecast(variable, label, 64))}
                    </>
                  ),
                )}
                {loadSource && renderFolder(
                  LOAD_FORECAST_NODE, "Load forecast", Object.keys(LOAD_FORECAST_VARIABLES).length, 44, "load-forecast",
                  () => Object.entries(LOAD_FORECAST_VARIABLES).map(([variable, label]) =>
                    renderSelectableRow(loadForecastSelectionId(variable), label, 64, {
                      badge: "forecast", title: "Load forecast (intelli-gateway): similar-day profile, 15-minute intervals",
                    }),
                  ),
                )}
              </>
            ),
          )}

          {siteExpanded && devices.map(device => {
            const deviceFunctions = functionsFor(functions, device.deviceType);
            const isDeviceExpanded = expandedNodes.has(device.deviceName);
            return (
              <div key={device.deviceId}>
                <div
                  className="flex items-center py-1 px-2 hover:bg-muted/50 rounded cursor-pointer bg-muted/30 font-medium"
                  style={{ paddingLeft: '24px' }}
                  onClick={() => toggleNode(device.deviceName)}
                >
                  {isDeviceExpanded ? <ChevronDown className="w-4 h-4 mr-1" /> : <ChevronRight className="w-4 h-4 mr-1" />}
                  <span className="text-sm">{device.deviceName}</span>
                </div>

                {isDeviceExpanded && POINT_GROUP_ORDER.map(group => [group, listedPoints(device.groups[group])] as const)
                  .filter(([, points]) => points.length > 0)
                  .map(([group, points]) => renderFolder(
                    `${device.deviceId}:${group}`, POINT_GROUP_LABELS[group], points.length, 40, `point-group-${group}`,
                    () => points.map(point => renderPoint(point, 60)),
                  ))}

                {isDeviceExpanded && deviceFunctions.length > 0 && renderFolder(
                  deviceFunctionsNode(device.deviceId), "Functions", deviceFunctions.length, 40, "point-group-functions",
                  () => deviceFunctions.map(endpoint => renderFunction(endpoint, 60, device.deviceId)),
                )}
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
