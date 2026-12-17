import { useState } from "react";
import { useInfiniteQuery, useQuery } from "@tanstack/react-query";
import { auditEventsApi, usersApi } from "@/api";
import { getErrorMessage } from "@/api/client";
import type { AuditEvent } from "@/api/types/auditEvents";
import { Button } from "@/components/ui/button";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { isAdminRole, useAuth } from "@/shared/hooks/useAuth";
import { formatDateTimeOrNever } from "@/shared/lib/format";
import {
  AUDIT_OUTCOME_LABELS,
  AUDIT_SOURCE_LABELS,
  auditActionLabel,
  auditActorLabel,
  auditSourceLabel,
  auditTargetLabel,
} from "./lib/describeAuditEvent";
import { mergeAuditEvents, type AuditSourceState } from "./lib/mergeAuditEvents";

type SourceFilter = "all" | "backend-ot" | "intelli-gateway";

// One audit log, newest first, merged from every service's (the same AuditEvent shape, kept 30
// days): changes to the sites' data from backend-ot (admins: their sites; super admins: every site)
// and logins and account changes from intelli-gateway (super admins only).
export default function AuditLogPage() {
  const { user } = useAuth();
  const allowed = isAdminRole(user?.role);
  const superAdmin = user?.role === "super_admin";
  const [filter, setFilter] = useState<SourceFilter>("all");

  const siteChanges = useInfiniteQuery({
    queryKey: ["audit-events", "backend-ot"],
    queryFn: ({ pageParam }) => auditEventsApi.listSiteChanges({ before: pageParam }),
    initialPageParam: null as number | null,
    getNextPageParam: lastPage => lastPage.next_before ?? undefined,
    enabled: allowed,
  });
  const accountEvents = useInfiniteQuery({
    queryKey: ["audit-events", "intelli-gateway"],
    queryFn: ({ pageParam }) => auditEventsApi.listAccountEvents({ before: pageParam }),
    initialPageParam: null as number | null,
    getNextPageParam: lastPage => lastPage.next_before ?? undefined,
    enabled: superAdmin,
  });
  const { data: accounts = [] } = useQuery({ queryKey: ["users"], queryFn: usersApi.list, enabled: superAdmin });
  const emailOf = (userId: string) => accounts.find(account => String(account.id) === userId)?.email;

  if (!allowed) {
    return (
      <div className="p-4 md:p-6">
        <h1 className="text-2xl md:text-3xl font-bold">Audit log</h1>
        <p className="text-muted-foreground mt-2">Only administrators see the audit log.</p>
      </div>
    );
  }

  // The sources shown: each one the user may read, picked by the filter, that hasn't failed.
  const queries = [
    { source: "backend-ot", query: siteChanges, readable: true },
    { source: "intelli-gateway", query: accountEvents, readable: superAdmin },
  ].filter(({ source, query, readable }) => readable && !query.isError && (filter === "all" || filter === source));
  const sourceStates: AuditSourceState<AuditEvent>[] = queries.map(({ query }) => ({
    events: query.data?.pages.flatMap(page => page.events) ?? [],
    hasMore: query.data === undefined || query.hasNextPage,
  }));
  const { rows, sourcesToLoad } = mergeAuditEvents(sourceStates);
  const loading = queries.some(({ query }) => query.isLoading || query.isFetchingNextPage);
  const loadOlder = () => sourcesToLoad.forEach(index => queries[index].query.fetchNextPage());

  return (
    <div className="p-4 md:p-6 space-y-4">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="text-2xl md:text-3xl font-bold text-foreground">Audit log</h1>
          <p className="text-muted-foreground mt-1">
            {superAdmin
              ? "Changes on every site, logins and account changes, newest first, refused ones included. Kept 30 days."
              : "Changes on your sites, newest first, refused ones included. Kept 30 days."}
          </p>
        </div>
        {superAdmin && (
          <Select value={filter} onValueChange={value => setFilter(value as SourceFilter)}>
            <SelectTrigger className="w-full sm:w-56" aria-label="Show"><SelectValue /></SelectTrigger>
            <SelectContent>
              <SelectItem value="all">Everything</SelectItem>
              <SelectItem value="backend-ot">{AUDIT_SOURCE_LABELS["backend-ot"]}</SelectItem>
              <SelectItem value="intelli-gateway">{AUDIT_SOURCE_LABELS["intelli-gateway"]}</SelectItem>
            </SelectContent>
          </Select>
        )}
      </div>
      {siteChanges.isError && <p className="text-destructive">Could not load the site changes: {getErrorMessage(siteChanges.error)}</p>}
      {accountEvents.isError && <p className="text-destructive">Could not load the logins and account changes: {getErrorMessage(accountEvents.error)}</p>}
      <div className="overflow-x-auto rounded-md border">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>When</TableHead>
              <TableHead>Who</TableHead>
              <TableHead>What</TableHead>
              <TableHead>On</TableHead>
              <TableHead>Site</TableHead>
              <TableHead>Result</TableHead>
              <TableHead>Address</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {rows.map(event => (
              <TableRow key={`${event.source}:${event.id}`}>
                <TableCell className="whitespace-nowrap">{formatDateTimeOrNever(event.occurred_at)}</TableCell>
                <TableCell>
                  {auditActorLabel(event, emailOf)}
                  {event.actor_roles.length > 0 && <span className="text-muted-foreground"> ({event.actor_roles.join(", ")})</span>}
                </TableCell>
                <TableCell className="whitespace-nowrap">
                  {auditActionLabel(event)}
                  <span className="block text-xs text-muted-foreground">{auditSourceLabel(event)}</span>
                </TableCell>
                <TableCell className="font-mono text-xs break-all">{auditTargetLabel(event, emailOf)}</TableCell>
                <TableCell>{event.site_id ?? "—"}</TableCell>
                <TableCell className={event.outcome === "ok" ? undefined : "text-destructive"}>
                  {AUDIT_OUTCOME_LABELS[event.outcome]}
                  {event.detail && <span className="block text-xs text-muted-foreground">{event.detail}</span>}
                </TableCell>
                <TableCell className="whitespace-nowrap">{event.client_ip ?? ""}</TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </div>
      {loading && <p className="text-muted-foreground">Loading...</p>}
      {!loading && rows.length === 0 && sourcesToLoad.length === 0 && <p className="text-muted-foreground">Nothing recorded in the last 30 days.</p>}
      {sourcesToLoad.length > 0 && !loading && (
        <Button variant="outline" onClick={loadOlder}>Older</Button>
      )}
    </div>
  );
}
