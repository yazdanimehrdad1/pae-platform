import { useState } from "react";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

// An item's id. A stored item's id is fixed (point names, Modbus and event scenarios use it): to
// "rename" one, remove it and add another. A new item's id can change until the site is saved;
// the change applies on leaving the field (or Enter), so references follow one rename at a time.
export function IdField({
  label,
  id,
  fixed,
  problem,
  onRename,
}: {
  label: string;
  id: string;
  fixed: boolean;
  problem: (candidate: string) => string | null;
  onRename: (to: string) => void;
}) {
  const [text, setText] = useState(id);
  const inputId = `site-id-${label}-${id}`;
  const error = text === id ? null : problem(text);
  const commit = () => {
    if (text !== id && !problem(text)) onRename(text);
  };
  if (fixed) {
    return (
      <div className="space-y-1">
        <Label>Id</Label>
        <p className="py-2 text-sm text-foreground" title="Saved items keep their id: point names and Modbus use it">
          {id} <span className="text-xs text-muted-foreground">(fixed)</span>
        </p>
      </div>
    );
  }
  return (
    <div className="space-y-1">
      <Label htmlFor={inputId}>Id</Label>
      <Input
        id={inputId}
        value={text}
        aria-label={`${label} id`}
        aria-invalid={Boolean(error)}
        onChange={(event) => setText(event.target.value)}
        onBlur={commit}
        onKeyDown={(event) => event.key === "Enter" && commit()}
      />
      {error && (
        <p role="alert" className="text-xs text-destructive">
          {error}
        </p>
      )}
    </div>
  );
}
