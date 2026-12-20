"use client";

import { useQuery } from "@tanstack/react-query";
import { Activity, Database, FileWarning, Gauge, Shield, Users } from "lucide-react";
import { apiFetch } from "@/lib/api";
import type { AdminOverview, ModerationQueue } from "@/lib/types";
import { ErrorNote, Skeleton } from "@/components/ui";
import { cn } from "@/lib/cn";

export function OverviewPanel() {
  const overviewQuery = useQuery({
    queryKey: ["admin-overview"],
    queryFn: () => apiFetch<AdminOverview>("/api/v1/admin/overview"),
  });
  const queueQuery = useQuery({
    queryKey: ["moderation-queue"],
    queryFn: () => apiFetch<ModerationQueue>("/api/v1/moderation/queue?limit=5"),
  });

  if (overviewQuery.isLoading) return <Skeleton className="h-64 w-full" />;
  if (overviewQuery.isError || !overviewQuery.data) return <ErrorNote error={overviewQuery.error} />;

  const data = overviewQuery.data;
  const groups: Array<{ label: string; icon: typeof Users; values: Record<string, number> }> = [
    { label: "People", icon: Users, values: data.users },
    { label: "Content", icon: FileWarning, values: data.content },
    { label: "Moderation", icon: Shield, values: data.moderation },
    { label: "Data", icon: Database, values: data.data },
  ];

  return (
    <div>
      <h1 className="page-title">Platform dashboard</h1>
      <p className="mt-2 max-w-[72ch] text-[12px] leading-relaxed text-muted">
        Counts across people, content, moderation and data. People &amp; sessions and System &amp; storage add live
        operational views.
      </p>
      <div className="mt-4 grid gap-0 border border-rule sm:grid-cols-2 lg:grid-cols-4">
        {groups.map((group, index) => {
          const Icon = group.icon;
          return (
            <div
              key={group.label}
              className={cn("p-4", index > 0 && "border-t border-rule sm:border-t-0 sm:border-l")}
            >
              <p className="flex items-center gap-2 text-[11px] font-semibold uppercase tracking-[0.07em] text-muted">
                <Icon size={13} aria-hidden /> {group.label}
              </p>
              <dl className="mt-2 space-y-1.5">
                {Object.entries(group.values).map(([key, value]) => (
                  <div key={key} className="flex items-baseline justify-between gap-2">
                    <dt className="text-[11.5px] capitalize text-muted">{key.replaceAll("_", " ")}</dt>
                    <dd className="data-num text-[16px] font-semibold text-ink">{value}</dd>
                  </div>
                ))}
              </dl>
            </div>
          );
        })}
      </div>
      <div className="mt-4 grid gap-4 lg:grid-cols-[minmax(0,1fr)_340px]">
        <div className="border border-rule bg-surface p-4">
          <div className="flex items-center justify-between gap-2">
            <h2 className="flex items-center gap-2 text-[14px] font-semibold">
              <Activity size={15} aria-hidden /> Queue snapshot
            </h2>
            <span className="text-[11px] text-muted">Live</span>
          </div>
          {queueQuery.data ? (
            <dl className="mt-2 grid grid-cols-2 gap-2 sm:grid-cols-3">
              {Object.entries(queueQuery.data.counts).map(([key, value]) => (
                <div key={key} className="border-t border-rule pt-1.5">
                  <dt className="text-[10.5px] capitalize text-muted">{key.replaceAll("_", " ")}</dt>
                  <dd className="data-num text-[18px] font-semibold">{value}</dd>
                </div>
              ))}
            </dl>
          ) : (
            <Skeleton className="mt-2 h-16 w-full" />
          )}
        </div>
        <div className="border border-rule bg-panel/45 p-4">
          <h2 className="flex items-center gap-2 text-[13px] font-semibold">
            <Gauge size={14} aria-hidden /> Operational habits
          </h2>
          <ul className="mt-1.5 space-y-1 text-[11.5px] leading-snug text-muted">
            <li>Review source attribution before publishing.</li>
            <li>Never activate a partially imported path version.</li>
            <li>Resolve reports only with an explicit note.</li>
            <li>Check the audit trail after moderation.</li>
            <li>Use the runbook when an import fails.</li>
          </ul>
        </div>
      </div>
    </div>
  );
}
