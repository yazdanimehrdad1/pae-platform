import { useState } from "react";
import { getErrorMessage } from "@/api/client";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useDuplicateSite } from "../hooks/usePowerflow";
import { siteNameProblem } from "../lib/siteDraft";

// Copies a stored site's config under a new name (a custom site). Its event scenarios aren't
// copied. The new site is selected, ready to edit in Site settings.
export function DuplicateSiteDialog({
  source,
  taken,
  onClose,
  onCreated,
}: {
  source: string;
  taken: string[];
  onClose: () => void;
  onCreated: (name: string) => void;
}) {
  const [name, setName] = useState(`${source}_copy`);
  const duplicate = useDuplicateSite((created) => {
    onCreated(created);
    onClose();
  });
  const problem = siteNameProblem(name, taken);
  return (
    <Dialog open onOpenChange={(open) => !open && onClose()}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Duplicate {source}</DialogTitle>
          <DialogDescription>
            A new custom site with a copy of {source}'s config: grid, collectors, assets, ratings and Modbus slots. Its
            event scenarios stay with {source}.
          </DialogDescription>
        </DialogHeader>
        <div className="space-y-1">
          <Label htmlFor="duplicate-name">New site name</Label>
          <Input id="duplicate-name" value={name} aria-invalid={Boolean(problem)} onChange={(event) => setName(event.target.value)} />
          {problem && <p className="text-xs text-destructive">{problem}</p>}
          {duplicate.isError && (
            <p role="alert" className="text-xs text-destructive">
              {getErrorMessage(duplicate.error, "Duplicating the site failed")}
            </p>
          )}
        </div>
        <DialogFooter>
          <Button variant="outline" onClick={onClose}>
            Cancel
          </Button>
          <Button disabled={Boolean(problem) || duplicate.isPending} onClick={() => duplicate.mutate({ source, name })}>
            {duplicate.isPending ? "Duplicating..." : "Duplicate"}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
