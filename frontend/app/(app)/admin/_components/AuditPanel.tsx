"use client";

import { useQuery } from "@tanstack/react-query";
import { apiFetch } from "@/lib/api";
import { formatDateTime } from "@/lib/format";
import type { AdminAuditResponse } from "@/lib/types";
import { ErrorNote, Skeleton } from "@/components/ui";

export function AuditPanel() {
  const auditQuery = useQuery({
    queryKey: ["admin-audit"],
    queryFn: () => apiFetch<AdminAuditResponse>("/api/v1/admin/audit?limit=80"),
  });

  if (auditQuery.isLoading) return <Skeleton className="h-64 w-full" />;
  if (auditQuery.isError) return <ErrorNote error={auditQuery.error} />;

  return (
    <div>
      <h1 className="page-title">Audit log</h1>
      <p className="mt-2 max-w-[72ch] text-[12px] text-muted">
        Append-only moderation and administrative events. Request IDs connect an event to structured logs; IP addresses
        are hashed and never shown.
      </p>
      <div className="mt-3 border-t border-rule">
        {auditQuery.data?.items.map((event) => (
          <div
            key={event.id}
            className="grid gap-1 border-b border-rule py-2 sm:grid-cols-[180px_minmax(0,1fr)_auto] sm:items-baseline"
          >
            <span className="text-[10.5px] text-muted">{formatDateTime(event.created_at)}</span>
            <span className="text-[11.5px] text-ink-soft">
              <span className="font-semibold text-ink">{event.action}</span> · {event.entity_type}
              {event.entity_id ? ` · ${event.entity_id.slice(0, 8)}` : ""}
            </span>
            <span className="font-mono text-[9.5px] text-muted">{event.request_id?.slice(0, 8) ?? "—"}</span>
          </div>
        ))}
        {!auditQuery.data?.items.length ? <p className="py-3 text-[12px] text-muted">No audit events yet.</p> : null}
      </div>
    </div>
  );
}
