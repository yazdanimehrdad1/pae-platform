import { useEffect, useState } from "react";
import type { TimeRange } from "@/api/types/historian";
import type { RefreshSeconds } from "@/api/types/siteDashboards";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import { RANGE_LABELS, REFRESH_LABELS } from "../lib/series";


export interface DashboardSettings {
  name: string;
  description: string;
  range: TimeRange;
  refreshSeconds: RefreshSeconds;
}

interface DashboardSettingsDialogProps {
  open: boolean;
  title: string;
  submitLabel: string;
  initial: DashboardSettings;
  isSaving?: boolean;
  onSubmit: (settings: DashboardSettings) => void;
  onOpenChange: (open: boolean) => void;
}

// A dashboard's name, description and the time range and refresh it opens with: for a new one,
// or the one being edited.
export function DashboardSettingsDialog({ open, title, submitLabel, initial, isSaving, onSubmit, onOpenChange }: DashboardSettingsDialogProps) {
  const [settings, setSettings] = useState(initial);
  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => { if (open) setSettings(initial); }, [open]);
  const name = settings.name.trim();

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle>{title}</DialogTitle>
          <DialogDescription>Everyone who opens the site sees its dashboards.</DialogDescription>
        </DialogHeader>
        <form
          className="space-y-4"
          onSubmit={event => { event.preventDefault(); if (name) onSubmit({ ...settings, name }); }}
        >
          <div className="space-y-1.5">
            <Label htmlFor="dashboard-name">Name</Label>
            <Input id="dashboard-name" autoFocus maxLength={150} value={settings.name}
              onChange={event => setSettings({ ...settings, name: event.target.value })} />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="dashboard-description">Description</Label>
            <Textarea id="dashboard-description" rows={2} maxLength={2000} value={settings.description}
              onChange={event => setSettings({ ...settings, description: event.target.value })} />
          </div>
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <div className="space-y-1.5">
              <Label htmlFor="dashboard-range">Time range</Label>
              <Select value={settings.range} onValueChange={range => setSettings({ ...settings, range: range as TimeRange })}>
                <SelectTrigger id="dashboard-range"><SelectValue /></SelectTrigger>
                <SelectContent>
                  {Object.entries(RANGE_LABELS).map(([range, label]) => <SelectItem key={range} value={range}>{label}</SelectItem>)}
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="dashboard-refresh">Refresh</Label>
              <Select value={String(settings.refreshSeconds)}
                onValueChange={refresh => setSettings({ ...settings, refreshSeconds: Number(refresh) as RefreshSeconds })}>
                <SelectTrigger id="dashboard-refresh"><SelectValue /></SelectTrigger>
                <SelectContent>
                  {Object.entries(REFRESH_LABELS).map(([seconds, label]) => <SelectItem key={seconds} value={seconds}>{label}</SelectItem>)}
                </SelectContent>
              </Select>
            </div>
          </div>
          <DialogFooter>
            <Button type="button" variant="outline" onClick={() => onOpenChange(false)}>Cancel</Button>
            <Button type="submit" disabled={!name || isSaving}>{submitLabel}</Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
