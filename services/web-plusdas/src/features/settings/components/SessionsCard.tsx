import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { MonitorSmartphone } from "lucide-react";
import { securityApi } from "@/api";
import { getErrorMessage } from "@/api/client";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { formatDateTimeOrNever } from "@/shared/lib/format";
import { toast } from "@/shared/hooks/useToast";

const SESSIONS_KEY = ["me", "sessions"];

// The browsers and devices logged in to this account: log one out, or every one but this.
export function SessionsCard() {
  const queryClient = useQueryClient();
  const sessions = useQuery({ queryKey: SESSIONS_KEY, queryFn: securityApi.listSessions });
  const refresh = () => queryClient.invalidateQueries({ queryKey: SESSIONS_KEY });
  const failed = (error: unknown) =>
    toast({ title: "Could not log out", description: getErrorMessage(error), variant: "destructive" });

  const endOne = useMutation({ mutationFn: securityApi.endSession, onSuccess: refresh, onError: failed });
  const endOthers = useMutation({
    mutationFn: securityApi.endOtherSessions,
    onSuccess: ({ ended }) => { refresh(); toast({ title: `Logged out ${ended} other session${ended === 1 ? "" : "s"}` }); },
    onError: failed,
  });

  const others = (sessions.data ?? []).filter(session => !session.current).length;

  return (
    <Card>
      <CardHeader>
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 bg-gradient-primary rounded-lg flex items-center justify-center">
            <MonitorSmartphone className="w-5 h-5 text-white" />
          </div>
          <div>
            <CardTitle>Where you're logged in</CardTitle>
            <CardDescription>A session ends after 8 hours unused, and 7 days after login in any case.</CardDescription>
          </div>
        </div>
      </CardHeader>
      <CardContent className="space-y-3">
        {sessions.isError && <p className="text-sm text-destructive">{getErrorMessage(sessions.error)}</p>}
        <ul className="divide-y divide-border rounded-md border">
          {(sessions.data ?? []).map(session => (
            <li key={session.session_id} className="flex flex-wrap items-center justify-between gap-2 p-3 text-sm">
              <div className="min-w-0">
                <p className="truncate font-medium text-foreground">
                  {session.user_agent || "Unknown browser"}
                  {session.current && <span className="ml-2 text-xs text-primary">(this browser)</span>}
                </p>
                <p className="text-muted-foreground">
                  {session.client_ip || "unknown address"} · last used {formatDateTimeOrNever(session.last_seen_at)} · logged in {formatDateTimeOrNever(session.created_at)}
                </p>
              </div>
              {!session.current && (
                <Button size="sm" variant="outline" disabled={endOne.isPending}
                  onClick={() => endOne.mutate(session.session_id)}>
                  Log out
                </Button>
              )}
            </li>
          ))}
        </ul>
        <Button variant="outline" disabled={others === 0 || endOthers.isPending} onClick={() => endOthers.mutate()}>
          Log out everywhere else
        </Button>
      </CardContent>
    </Card>
  );
}
