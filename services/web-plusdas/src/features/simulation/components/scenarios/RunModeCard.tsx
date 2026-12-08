import { useState } from "react";
import { powerflowApi } from "@/api";
import type { PlannedEvent, RandomEventsReport } from "@/api/types/powerflow";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { RadioGroup, RadioGroupItem } from "@/components/ui/radio-group";
import { Switch } from "@/components/ui/switch";
import { usePowerflowCommand, useRandomEvents, useRunPreset, useRunPresets } from "../../hooks/usePowerflow";

const MANUAL = "manual";
const DEFAULT_EVENTS_PER_DAY = 3;
const MAX_EVENTS_PER_DAY = 24;

interface Props {
  enabled: boolean; // only the active site has run modes
}

function simTimeLabel(simTime: string): string {
  return `${new Date(simTime).toISOString().replace("T", " ").slice(5, 16)} UTC`;
}

function span(range: { min: number; max: number }): string {
  return range.min === range.max ? String(range.min) : `${range.min}-${range.max}`;
}

function isEventsPerDayValid(text: string): boolean {
  const value = Number(text);
  return Number.isInteger(value) && value >= 1 && value <= MAX_EVENTS_PER_DAY;
}

function UpcomingEvents({ report }: { report: RandomEventsReport }) {
  return (
    <div className="space-y-2" data-random-events-upcoming>
      <p className="text-xs text-muted-foreground">
        Drawing from {report.scenarios.length} event scenario{report.scenarios.length === 1 ? "" : "s"} ·{" "}
        {report.started} started, {report.skipped} skipped (still running) so far
      </p>
      {report.upcoming.length === 0 ? (
        <p className="text-xs text-muted-foreground">Nothing more planned for this sim day.</p>
      ) : (
        <ul className="flex flex-wrap gap-2">
          {report.upcoming.map((event: PlannedEvent) => (
            <li key={`${event.step}-${event.scenario}`}>
              <Badge variant="outline" className="gap-1 font-normal" title={`Starts at sim step ${event.step}`}>
                <span className="font-medium">{event.scenario}</span>
                <span className="text-muted-foreground">{simTimeLabel(event.sim_time)}</span>
              </Badge>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

// The run mode of the active site, above the detailed cards. Manual: nothing is preselected (the
// cards below as they are). A preset: powerflow sets each BESS's SOC (random within the preset's
// range) and efficiency and starts auto dispatch, every value drawn separately per BESS; editing auto dispatch or a
// battery by hand returns to Manual. Random events, with either: powerflow starts the site's event
// scenarios at random times, a few per sim day.
export function RunModeCard({ enabled }: Props) {
  const presets = useRunPresets().data ?? [];
  const current = useRunPreset(enabled).data;
  const randomEvents = useRandomEvents(enabled).data;
  const command = usePowerflowCommand("Changing the run mode failed");
  const [eventsPerDay, setEventsPerDay] = useState<string | null>(null); // null = not edited
  const disabled = !enabled || command.isPending;
  const selected = enabled ? current?.name ?? MANUAL : MANUAL;
  const selectedPreset = presets.find((preset) => preset.name === selected);
  const randomOn = enabled && Boolean(randomEvents?.enabled);
  const eventsPerDayText = eventsPerDay ?? String(randomEvents?.events_per_day ?? DEFAULT_EVENTS_PER_DAY);
  const eventsPerDayValid = isEventsPerDayValid(eventsPerDayText);

  const choose = (value: string) =>
    command.mutate(() => powerflowApi.setRunPreset({ name: value === MANUAL ? null : value }));
  const sendRandomEvents = (on: boolean) =>
    command.mutate(
      () =>
        powerflowApi.setRandomEvents({
          enabled: on,
          events_per_day: eventsPerDayValid ? Number(eventsPerDayText) : DEFAULT_EVENTS_PER_DAY,
        }),
      { onSuccess: () => setEventsPerDay(null) },
    );

  return (
    <Card data-run-mode>
      <CardHeader>
        <CardTitle>Run mode</CardTitle>
        <CardDescription>
          {enabled
            ? "Run it by hand, or let a preset set auto dispatch and the batteries for you. Random events can be added to either."
            : "Activate this site to choose how it runs."}
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-5">
        <div className="space-y-2">
          <Label>Auto dispatch and batteries</Label>
          <RadioGroup value={selected} onValueChange={choose} disabled={disabled} className="flex flex-wrap gap-x-6 gap-y-2">
            <div className="flex items-center gap-2">
              <RadioGroupItem value={MANUAL} id="run-mode-manual" />
              <Label htmlFor="run-mode-manual" className="font-normal">Manual</Label>
            </div>
            {presets.map((preset) => (
              <div key={preset.name} className="flex items-center gap-2">
                <RadioGroupItem value={preset.name} id={`run-mode-${preset.name}`} />
                <Label htmlFor={`run-mode-${preset.name}`} className="font-normal">{preset.label}</Label>
              </div>
            ))}
          </RadioGroup>
          <p className="text-xs text-muted-foreground">
            {selectedPreset
              ? `${selectedPreset.description} Each BESS drew its own values: SOC window, power, rest, noise and start direction (see Auto dispatch below), a starting SOC of ${span(selectedPreset.initial_soc_pct)} % and ${span(selectedPreset.round_trip_efficiency_pct)} % round trip. Choose Manual, then the preset again, for new draws.`
              : "Nothing is preselected: set auto dispatch and the batteries below yourself."}
          </p>
        </div>

        <div className="space-y-3 border-t pt-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-3">
              <Switch
                id="random-events"
                checked={randomOn}
                disabled={disabled || (!randomOn && !eventsPerDayValid)}
                aria-label="Random events"
                onCheckedChange={sendRandomEvents}
              />
              <Label htmlFor="random-events">Random events</Label>
            </div>
            <div className="flex items-center gap-2">
              <Label htmlFor="random-events-per-day" className="text-xs font-normal text-muted-foreground">
                Events per sim day
              </Label>
              <Input
                id="random-events-per-day"
                type="number"
                min={1}
                max={MAX_EVENTS_PER_DAY}
                className="h-8 w-20"
                value={eventsPerDayText}
                disabled={disabled}
                onChange={(event) => setEventsPerDay(event.target.value)}
              />
              {randomOn && (
                <Button
                  size="sm"
                  variant="outline"
                  disabled={disabled || eventsPerDay === null || !eventsPerDayValid}
                  onClick={() => sendRandomEvents(true)}
                >
                  Apply
                </Button>
              )}
            </div>
          </div>
          {randomOn && randomEvents ? (
            <UpcomingEvents report={randomEvents} />
          ) : (
            <p className="text-xs text-muted-foreground">
              Off. On: the site's event scenarios below start at random times through every sim day (1 to {MAX_EVENTS_PER_DAY} a day).
            </p>
          )}
        </div>
      </CardContent>
    </Card>
  );
}
