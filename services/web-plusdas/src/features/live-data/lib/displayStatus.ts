import type { ModbusSessionState } from "../types";

const ATTACHMENT_STYLES: Record<string, string> = {
  connecting: "bg-warning/10 text-warning border-warning",
  streaming: "bg-success/10 text-success border-success",
  error: "bg-destructive/10 text-destructive border-destructive",
};

const SERVER_STATUS_STYLES: Record<string, string> = {
  active: "bg-muted text-muted-foreground border-border",
  stopped: "bg-secondary text-secondary-foreground border-border",
  done: "bg-secondary text-secondary-foreground border-border",
};

export function getDisplayStatus(session: ModbusSessionState): { label: string; className: string } {
  if (session.attachment !== 'idle') {
    return { label: session.attachment, className: ATTACHMENT_STYLES[session.attachment] };
  }
  return {
    label: session.serverStatus,
    className: SERVER_STATUS_STYLES[session.serverStatus] ?? "bg-muted text-muted-foreground border-border",
  };
}
