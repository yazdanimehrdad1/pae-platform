import { useState } from "react";
import type { DevicePoint } from "@/api/types/devicePoints";
import {
  AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogDescription,
  AlertDialogFooter, AlertDialogHeader, AlertDialogTitle,
} from "@/components/ui/alert-dialog";
import { Checkbox } from "@/components/ui/checkbox";

// Deleting a point: soft (restorable from the Deleted tab) or, once confirmed, permanent. An
// already soft-deleted point can only be deleted permanently.
export function DeletePointDialog({ point, isDeleting, onDelete, onClose }: {
  /** The point to delete; null closes the dialog. */
  point: DevicePoint | null;
  isDeleting: boolean;
  onDelete: (point: DevicePoint, mode: "soft" | "hard") => void;
  onClose: () => void;
}) {
  const [hardDeleteConfirmed, setHardDeleteConfirmed] = useState(false);
  // A new point (or none) starts unconfirmed, also after a delete that closed the dialog.
  const [confirmedPointId, setConfirmedPointId] = useState<number | null>(null);
  if ((point?.id ?? null) !== confirmedPointId) {
    setConfirmedPointId(point?.id ?? null);
    setHardDeleteConfirmed(false);
  }

  return (
    <AlertDialog open={point !== null} onOpenChange={open => { if (!open) onClose(); }}>
      <AlertDialogContent>
        <AlertDialogHeader>
          <AlertDialogTitle>Delete "{point?.name}"?</AlertDialogTitle>
          <AlertDialogDescription>
            {point?.deleted_at
              ? "This point is already soft-deleted. Permanent deletion cannot be undone."
              : "Soft delete preserves the point — it can be restored later from the Deleted tab. Permanent deletion cannot be undone."}
          </AlertDialogDescription>
        </AlertDialogHeader>
        <div className="flex items-center gap-2 py-2">
          <Checkbox
            id="point-hard-delete-confirm"
            checked={hardDeleteConfirmed}
            onCheckedChange={(checked) => setHardDeleteConfirmed(checked === true)}
          />
          <label htmlFor="point-hard-delete-confirm" className="text-sm text-muted-foreground">
            I understand this cannot be undone
          </label>
        </div>
        <AlertDialogFooter>
          <AlertDialogCancel>Cancel</AlertDialogCancel>
          {!point?.deleted_at && (
            <AlertDialogAction
              onClick={(event) => {
                event.preventDefault();
                if (point) onDelete(point, "soft");
              }}
              disabled={isDeleting}
            >
              Delete
            </AlertDialogAction>
          )}
          <AlertDialogAction
            className="bg-destructive text-destructive-foreground hover:bg-destructive/90"
            disabled={!hardDeleteConfirmed || isDeleting}
            onClick={(event) => {
              event.preventDefault();
              if (point) onDelete(point, "hard");
            }}
          >
            Permanently Delete
          </AlertDialogAction>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  );
}
