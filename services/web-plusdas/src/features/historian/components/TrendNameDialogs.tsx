import { useState } from "react";
import {
  AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogDescription, AlertDialogFooter,
  AlertDialogHeader, AlertDialogTitle,
} from "@/components/ui/alert-dialog";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import type { Trend } from "../types";
import { MAX_TREND_NAME_LENGTH, MAX_TRENDS } from "../hooks/useTrendCollection";

// The Historian's trend dialogs: name a new trend, rename one, delete one.

function NameField({ id, value, onChange, onKeyDown, placeholder }: {
  id: string;
  value: string;
  onChange: (value: string) => void;
  onKeyDown: (event: React.KeyboardEvent<HTMLInputElement>) => void;
  placeholder?: string;
}) {
  return (
    <div className="space-y-4 py-4">
      <div className="space-y-2">
        <div className="flex items-center justify-between">
          <Label htmlFor={id}>Trend Name</Label>
          <span className={`text-xs ${value.length > MAX_TREND_NAME_LENGTH ? 'text-destructive' : 'text-muted-foreground'}`}>{value.length}/{MAX_TREND_NAME_LENGTH}</span>
        </div>
        <Input id={id} placeholder={placeholder} value={value}
          onChange={(event) => { if (event.target.value.length <= MAX_TREND_NAME_LENGTH) onChange(event.target.value); }} maxLength={MAX_TREND_NAME_LENGTH}
          onKeyDown={onKeyDown} />
      </div>
    </div>
  );
}

/** New trend: `onCreate` answers whether it was created (then the dialog clears and closes). */
export function CreateTrendDialog({ open, onOpenChange, trendCount, onCreate }: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  trendCount: number;
  onCreate: (name: string) => Promise<boolean>;
}) {
  const [name, setName] = useState('');
  const create = async () => {
    if (await onCreate(name)) {
      setName('');
      onOpenChange(false);
    }
  };
  const isFull = trendCount >= MAX_TRENDS;
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Create New Trend</DialogTitle>
          <DialogDescription>Give your trend a name. Maximum 15 characters, up to {MAX_TRENDS} trends ({trendCount}/{MAX_TRENDS} used).</DialogDescription>
        </DialogHeader>
        <NameField id="trend-name" placeholder="e.g., Power Analysis" value={name} onChange={setName}
          onKeyDown={(event) => { if (event.key === 'Enter' && name.trim() && name.length <= MAX_TREND_NAME_LENGTH && !isFull) create(); }} />
        <DialogFooter>
          <Button variant="outline" onClick={() => { onOpenChange(false); setName(''); }}>Cancel</Button>
          <Button onClick={create} disabled={!name.trim() || name.length > MAX_TREND_NAME_LENGTH || isFull}>Create Trend</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

/** Rename `trend` (null: closed). `onRename` answers whether the name was taken. */
export function RenameTrendDialog({ trend, onClose, onRename }: {
  trend: Trend | null;
  onClose: () => void;
  onRename: (trendId: string, name: string) => boolean;
}) {
  const [name, setName] = useState('');
  // Each trend opens with its own name.
  const [shownTrendId, setShownTrendId] = useState<string | null>(null);
  if ((trend?.id ?? null) !== shownTrendId) {
    setShownTrendId(trend?.id ?? null);
    setName(trend?.name ?? '');
  }
  const close = () => { onClose(); setName(''); };
  const save = () => { if (trend && onRename(trend.id, name)) close(); };
  return (
    <Dialog open={trend !== null} onOpenChange={open => { if (!open) onClose(); }}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Edit Trend</DialogTitle>
          <DialogDescription>Update the name of your trend. Maximum 15 characters.</DialogDescription>
        </DialogHeader>
        <NameField id="edit-trend-name" value={name} onChange={setName}
          onKeyDown={(event) => { if (event.key === 'Enter' && name.trim()) save(); if (event.key === 'Escape') close(); }} />
        <DialogFooter>
          <Button variant="outline" onClick={close}>Cancel</Button>
          <Button onClick={save} disabled={!name.trim() || name.length > MAX_TREND_NAME_LENGTH}>Save Changes</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

/** Confirm deleting `trend` (null: closed). */
export function DeleteTrendDialog({ trend, onClose, onDelete }: {
  trend: Trend | null;
  onClose: () => void;
  onDelete: (trendId: string) => void;
}) {
  return (
    <AlertDialog open={trend !== null} onOpenChange={open => { if (!open) onClose(); }}>
      <AlertDialogContent>
        <AlertDialogHeader>
          <AlertDialogTitle>Delete Trend</AlertDialogTitle>
          <AlertDialogDescription>Are you sure you want to delete "{trend?.name}"? This cannot be undone.</AlertDialogDescription>
        </AlertDialogHeader>
        <AlertDialogFooter>
          <AlertDialogCancel onClick={onClose}>Cancel</AlertDialogCancel>
          <AlertDialogAction onClick={() => { if (trend) onDelete(trend.id); onClose(); }} className="bg-destructive text-destructive-foreground hover:bg-destructive/90">Delete</AlertDialogAction>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  );
}
