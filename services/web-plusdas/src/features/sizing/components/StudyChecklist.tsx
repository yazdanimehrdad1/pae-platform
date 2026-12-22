import { AlertTriangle, CheckCircle2, CircleDashed } from "lucide-react";
import type { SizingChecklist } from "@/api/types/optimizer";

const ICONS = {
  ok: <CheckCircle2 aria-label="Done" className="h-4 w-4 shrink-0 text-emerald-600" />,
  warning: <AlertTriangle aria-label="Warning" className="h-4 w-4 shrink-0 text-amber-500" />,
  missing: <CircleDashed aria-label="Missing" className="h-4 w-4 shrink-0 text-muted-foreground" />,
};

/** What the optimizer says the saved study still needs (missing blocks a run, a warning doesn't). */
export function StudyChecklist({ checklist }: { checklist: SizingChecklist }) {
  return (
    <ul className="space-y-2">
      {checklist.items.map(item => (
        <li key={item.key} className="flex items-start gap-2 text-sm">
          {ICONS[item.status]}
          <div>
            <p className="font-medium">{item.label}</p>
            <p className="text-xs text-muted-foreground">{item.detail}</p>
          </div>
        </li>
      ))}
    </ul>
  );
}
