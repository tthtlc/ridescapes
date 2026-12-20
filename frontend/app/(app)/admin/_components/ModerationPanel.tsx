"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowUpRight, Check } from "lucide-react";
import { apiFetch, errorMessage } from "@/lib/api";
import { formatDateTime } from "@/lib/format";
import type { ModerationQueue } from "@/lib/types";
import { Button, ErrorNote, Skeleton, Textarea } from "@/components/ui";

export function ModerationPanel() {
  const queryClient = useQueryClient();
  const [note, setNote] = useState("");
  const queueQuery = useQuery({
    queryKey: ["moderation-queue", "admin"],
    queryFn: () => apiFetch<ModerationQueue>("/api/v1/moderation/queue?limit=100"),
  });
  const actionMutation = useMutation({
    mutationFn: ({ targetType, targetId, action }: { targetType: string; targetId: string; action: string }) =>
      apiFetch("/api/v1/moderation/actions", {
        method: "POST",
        body: {
          target_type: targetType,
          target_id: targetId,
          action,
          reason: note.trim() || "Reviewed in the RideScapes moderation queue.",
          notes: note.trim() || undefined,
        },
      }),
    onSuccess: () => {
      setNote("");
      void queryClient.invalidateQueries({ queryKey: ["moderation-queue"] });
      void queryClient.invalidateQueries({ queryKey: ["moderation-queue", "admin"] });
      void queryClient.invalidateQueries({ queryKey: ["admin-overview"] });
    },
  });

  if (queueQuery.isLoading) return <Skeleton className="h-72 w-full" />;
  if (queueQuery.isError || !queueQuery.data) return <ErrorNote error={queueQuery.error} />;

  return (
    <div>
      <div className="flex flex-wrap items-end justify-between gap-2">
        <div>
          <h1 className="page-title">Moderation</h1>
          <p className="mt-2 max-w-[72ch] text-[12px] leading-relaxed text-muted">
            The queue contains pending observations, path reports, social ride reports, appeals and media scans. A
            moderation action is audited and notifies the affected user where applicable.
          </p>
        </div>
        <span className="chip">{queueQuery.data.items.length} items</span>
      </div>
      <div className="mt-3 border border-rule bg-surface p-3">
        <label className="text-[11px] font-semibold text-ink" htmlFor="moderation-note">
          Moderation note (used for this action)
        </label>
        <Textarea
          id="moderation-note"
          className="mt-1 min-h-[62px] text-[12px]"
          value={note}
          onChange={(event) => setNote(event.target.value)}
          placeholder="What did you verify? Use plain language; do not include private contact details."
          maxLength={2000}
        />
        {actionMutation.isError ? (
          <p className="mt-1 text-[11px] text-danger">{errorMessage(actionMutation.error)}</p>
        ) : null}
        {actionMutation.isSuccess ? (
          <p className="mt-1 text-[11px] text-park">Action recorded. The queue was refreshed.</p>
        ) : null}
      </div>
      <div className="mt-3 border-t border-rule">
        {queueQuery.data.items.map((item) => {
          const actions =
            item.kind === "nature_observation"
              ? [
                  { label: "Approve", action: "approve" },
                  { label: "Reject", action: "reject" },
                ]
              : item.kind === "report"
                ? [
                    { label: "Verify", action: "verify" },
                    { label: "Resolve", action: "resolve" },
                    { label: "Dismiss", action: "dismiss" },
                  ]
                : item.kind === "ride_report"
                  ? [
                      { label: "Resolve", action: "resolve" },
                      { label: "Dismiss", action: "dismiss" },
                    ]
                  : [];
          return (
            <div
              key={`${item.kind}-${item.id}`}
              className="grid gap-2 border-b border-rule py-3 sm:grid-cols-[minmax(0,1fr)_auto] sm:items-start"
            >
              <div className="min-w-0">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="chip">{item.kind.replaceAll("_", " ")}</span>
                  <span className="text-[10.5px] font-medium text-muted">{item.status.replaceAll("_", " ")}</span>
                  {item.sensitivity ? <span className="chip chip-ochre">{item.sensitivity}</span> : null}
                  {item.severity ? <span className="chip">Severity {item.severity}</span> : null}
                </div>
                <p className="mt-1 text-[13px] font-semibold text-ink">{item.title}</p>
                <p className="mt-0.5 max-w-[90ch] text-[11.5px] leading-relaxed text-muted">{item.summary}</p>
                <p className="mt-0.5 text-[10px] text-muted">
                  {item.reported_at ? formatDateTime(item.reported_at) : "No timestamp"}
                </p>
              </div>
              <div className="flex flex-wrap items-center gap-1.5">
                {actions.map((action) => (
                  <Button
                    key={action.action}
                    size="sm"
                    variant={action.action === "dismiss" || action.action === "reject" ? "ghost" : "secondary"}
                    loading={actionMutation.isPending}
                    onClick={() =>
                      actionMutation.mutate({ targetType: item.kind, targetId: item.id, action: action.action })
                    }
                  >
                    {action.label}
                  </Button>
                ))}
                {item.links.api ? (
                  <a
                    href={item.links.api}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex min-h-[36px] items-center gap-1 px-1.5 text-[11px] font-semibold text-ink-soft underline underline-offset-2"
                  >
                    Record <ArrowUpRight size={11} aria-hidden />
                  </a>
                ) : null}
              </div>
            </div>
          );
        })}
        {!queueQuery.data.items.length ? (
          <div className="py-6 text-[13px] text-muted">
            <Check size={16} className="mb-1 text-park" aria-hidden /> The queue is clear.
          </div>
        ) : null}
      </div>
    </div>
  );
}
