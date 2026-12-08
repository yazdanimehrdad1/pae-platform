import type { ReactNode } from "react";
import { cn } from "@/lib/utils";

// What a panel shows instead of its data: loading, an error, or nothing to show.
export function PanelMessage({ children, tone = "muted" }: { children: ReactNode; tone?: "muted" | "error" }) {
  return (
    <div className={cn("flex h-full items-center justify-center p-2 text-center text-sm",
      tone === "error" ? "text-destructive" : "text-muted-foreground")}>
      {children}
    </div>
  );
}
