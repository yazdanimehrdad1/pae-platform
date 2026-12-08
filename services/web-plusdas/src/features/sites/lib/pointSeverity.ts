import { Info, OctagonAlert, TriangleAlert, type LucideIcon } from "lucide-react";
import type { PointSeverity } from "@/api/types/sites";

interface SeverityStyle {
  label: string;
  Icon: LucideIcon;
  textClass: string;
}

// Severity of a device's ALARM-class point (site health). Every level is shown with three cues
// (color, icon shape, word), so it reads in greyscale and for color-blind users.
export const POINT_SEVERITY: Record<PointSeverity, SeverityStyle> = {
  HIGH: { label: "High", Icon: OctagonAlert, textClass: "text-alarm-high" },
  MEDIUM: { label: "Medium", Icon: TriangleAlert, textClass: "text-alarm-medium" },
  LOW: { label: "Low", Icon: Info, textClass: "text-alarm-low" },
};
