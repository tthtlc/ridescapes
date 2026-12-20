"use client";

import { useQuery } from "@tanstack/react-query";
import { Database, HardDrive, Server } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { formatBytes, formatDateTime } from "@/lib/format";
import type { AdminSystemResponse } from "@/lib/types";
import { Button, ErrorNote, Notice, Skeleton } from "@/components/ui";
import { cn } from "@/lib/cn";

const STATUS_LABELS: Record<string, string> = {
  ok: "Ok",
  degraded: "Degraded",
  warning: "Warning",
  critical: "Critical",
  unavailable: "Unavailable",
};

function statusLabel(status: string): string {
  return STATUS_LABELS[status] ?? status;
}

function statusChipClass(status: string): string {
  if (status === "ok") return "chip chip-park";
  if (status === "warning" || status === "critical" || status === "degraded") return "chip chip-ochre";
  return "chip";
}

function meterStatus(percent: number | null): string {
  if (percent == null) return "unavailable";
  if (percent >= 90) return "critical";
  if (percent >= 80) return "warning";
  return "ok";
}

function UsageMeter({
  percent,
  status,
  label,
}: {
  percent: number | null;
  status: string;
  label: string;
}) {
  if (percent == null) return null;
  const value = Math.min(100, Math.max(0, percent));
  const tone =
    status === "critical" ? "bg-danger" : status === "warning" ? "bg-ochre" : "bg-park";
  return (
    <div
      className="mt-2 h-2 w-full overflow-hidden rounded-[1px] bg-panel"
      role="progressbar"
      aria-label={label}
      aria-valuemin={0}
      aria-valuemax={100}
      aria-valuenow={Math.round(value)}
      aria-valuetext={`${percent.toFixed(1)}% used`}
    >
      <div className={cn("h-full", tone)} style={{ width: `${value}%` }} />
    </div>
  );
}

function Metric({
  label,
  value,
  className,
}: {
  label: string;
  value: React.ReactNode;
  className?: string;
}) {
  return (
    <div className={className}>
      <dt className="data-label">{label}</dt>
      <dd className="mt-0.5 text-[12.5px] font-medium text-ink-soft">{value}</dd>
    </div>
  );
}

export function SystemPanel() {
  const systemQuery = useQuery({
    queryKey: ["admin-system"],
    queryFn: () => apiFetch<AdminSystemResponse>("/api/v1/admin/system"),
    refetchInterval: 60_000,
    staleTime: 30_000,
  });

  if (systemQuery.isLoading) return <Skeleton className="h-72 w-full" />;
  if (systemQuery.isError || !systemQuery.data) return <ErrorNote error={systemQuery.error} />;

  const data = systemQuery.data;
  const { database, storage, redis, services } = data;
  const mediaBackend = storage.backend === "s3" ? "S3 object storage" : "Local volume";

  return (
    <div>
      <div className="flex flex-wrap items-end justify-between gap-2">
        <div>
          <h1 className="page-title">System &amp; storage</h1>
          <p className="mt-2 max-w-[76ch] text-[12px] leading-relaxed text-muted">
            Database allocation, media-volume capacity and cache state from this API process. Missing probes are
            shown as unavailable rather than zero.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <p className="text-[10.5px] text-muted" aria-live="polite">
            Updated {formatDateTime(data.generated_at)}
          </p>
          <Button
            size="sm"
            variant="secondary"
            loading={systemQuery.isFetching}
            onClick={() => void systemQuery.refetch()}
          >
            Refresh
          </Button>
        </div>
      </div>

      <div className="mt-4 grid gap-0 border border-rule sm:grid-cols-2 lg:grid-cols-4">
        {[
          { label: "Database", status: database.status, note: database.status === "ok" ? database.version : database.reason },
          { label: "Redis", status: redis.status, note: redis.backend === "redis" ? redis.version : "In-process fallback" },
          { label: "Media", status: storage.status, note: mediaBackend },
          { label: "Environment", status: "ok", note: services.environment },
        ].map((item, index) => (
          <div
            key={item.label}
            className={cn("p-3", index > 0 && "border-t border-rule sm:border-t-0 sm:border-l")}
          >
            <p className="data-label">{item.label}</p>
            <p className="mt-1 flex flex-wrap items-center gap-1.5">
              <span className={statusChipClass(item.status)}>{statusLabel(item.status)}</span>
              <span className="truncate text-[10px] text-muted">{item.note ?? "—"}</span>
            </p>
          </div>
        ))}
      </div>

      <div className="mt-4 grid gap-4 lg:grid-cols-2">
        <section className="border border-rule bg-surface p-4 lg:col-span-2" aria-labelledby="admin-db-heading">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 id="admin-db-heading" className="flex items-center gap-2 text-[14px] font-semibold">
              <Database size={15} aria-hidden /> Database
            </h2>
            <span className={statusChipClass(database.status)}>{statusLabel(database.status)}</span>
          </div>
          <p className="data-label mt-3">Allocated database size</p>
          <p className="data-num mt-1 text-[28px] font-semibold leading-none text-ink">
            {database.size_bytes != null ? formatBytes(database.size_bytes) : "Unavailable"}
          </p>

          <dl className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <Metric label="PostgreSQL" value={database.version ?? "—"} />
            <Metric label="PostGIS" value={database.postgis_version ?? "—"} />
            <Metric
              label="Connections"
              value={`${database.connections.total ?? "—"} / ${database.connections.max ?? "—"}`}
            />
            <Metric
              label="Active / idle"
              value={`${database.connections.active ?? "—"} / ${database.connections.idle ?? "—"}`}
            />
          </dl>
          {database.connections.percent_used != null ? (
            <>
              <UsageMeter
                percent={database.connections.percent_used}
                status={meterStatus(database.connections.percent_used)}
                label="Database connections used"
              />
              <p className="mt-1 text-[10px] text-muted">
                {database.connections.percent_used.toFixed(1)}% of max connections
              </p>
            </>
          ) : null}

          {database.reason ? (
            <Notice tone="warning" className="mt-3" title="Some database metrics are unavailable">
              {database.reason}
            </Notice>
          ) : null}

          <div className="mt-4">
            <h3 className="text-[12px] font-semibold text-ink">Largest application tables</h3>
            {database.top_tables.length ? (
              <div className="mt-1 overflow-x-auto border-t border-rule">
                <table className="w-full min-w-[420px] border-collapse text-left text-[11.5px]">
                  <thead>
                    <tr>
                      <th scope="col" className="py-1.5 pr-3 font-semibold text-muted">Table</th>
                      <th scope="col" className="py-1.5 pr-3 text-right font-semibold text-muted">Size</th>
                      <th scope="col" className="py-1.5 text-right font-semibold text-muted">Share</th>
                    </tr>
                  </thead>
                  <tbody>
                    {database.top_tables.map((table) => {
                      const share =
                        database.size_bytes && table.bytes != null
                          ? (table.bytes / database.size_bytes) * 100
                          : null;
                      return (
                        <tr key={table.name} className="border-t border-rule">
                          <td className="py-1.5 pr-3 font-mono text-[10.5px] text-ink-soft">{table.name}</td>
                          <td className="data-num py-1.5 pr-3 text-right">{formatBytes(table.bytes)}</td>
                          <td className="data-num py-1.5 text-right text-muted">
                            {share != null ? `${share.toFixed(1)}%` : "—"}
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            ) : (
              <p className="mt-1 text-[11.5px] text-muted">No table sizes reported.</p>
            )}
          </div>
          <p className="mt-3 text-[10px] leading-snug text-muted">{database.note}</p>
        </section>

        <section className="border border-rule bg-surface p-4" aria-labelledby="admin-storage-heading">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 id="admin-storage-heading" className="flex items-center gap-2 text-[14px] font-semibold">
              <HardDrive size={15} aria-hidden /> Storage
            </h2>
            <span className={statusChipClass(storage.status)}>{statusLabel(storage.status)}</span>
          </div>
          <p className="data-label mt-3">Free on media volume</p>
          <p className="data-num mt-1 text-[28px] font-semibold leading-none text-ink">
            {storage.free_bytes != null ? formatBytes(storage.free_bytes) : "Unavailable"}
          </p>
          <p className="mt-1 break-all text-[10px] text-muted">
            {mediaBackend} · {storage.path}
          </p>

          {storage.percent_used != null ? (
            <>
              <UsageMeter
                percent={storage.percent_used}
                status={storage.status}
                label="Media volume used"
              />
              <p className="mt-1 text-[10.5px] text-muted">
                {formatBytes(storage.used_bytes)} used of {formatBytes(storage.total_bytes)} ·{" "}
                {formatBytes(storage.free_bytes)} free
              </p>
            </>
          ) : null}

          <dl className="mt-4 grid gap-3 sm:grid-cols-2">
            <Metric
              label="Tracked media"
              value={
                storage.tracked_asset_count != null
                  ? `${storage.tracked_asset_count} assets · ${formatBytes(storage.tracked_asset_bytes)}`
                  : "—"
              }
            />
            <Metric
              label="Storage backend"
              value={mediaBackend}
            />
          </dl>

          {!storage.available && storage.reason ? (
            <Notice tone="warning" className="mt-3" title="Storage metrics are unavailable">
              {storage.reason}
            </Notice>
          ) : null}
          <p className="mt-3 text-[10px] leading-snug text-muted">{storage.note}</p>
        </section>

        <section className="border border-rule bg-surface p-4" aria-labelledby="admin-redis-heading">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 id="admin-redis-heading" className="flex items-center gap-2 text-[14px] font-semibold">
              <Server size={15} aria-hidden /> Redis
            </h2>
            <span className={statusChipClass(redis.status)}>{statusLabel(redis.status)}</span>
          </div>

          <dl className="mt-3 space-y-2">
            <div className="flex items-baseline justify-between gap-2 border-t border-rule pt-2">
              <dt className="text-[11.5px] text-muted">Used memory</dt>
              <dd className="data-num text-[13px] font-semibold">
                {redis.used_memory_bytes != null ? formatBytes(redis.used_memory_bytes) : "—"}
              </dd>
            </div>
            <div className="flex items-baseline justify-between gap-2 border-t border-rule pt-2">
              <dt className="text-[11.5px] text-muted">Max memory</dt>
              <dd className="data-num text-[13px] font-semibold">
                {redis.maxmemory_bytes == null
                  ? "—"
                  : redis.maxmemory_bytes === 0
                    ? "No maxmemory set"
                    : formatBytes(redis.maxmemory_bytes)}
              </dd>
            </div>
            <div className="flex items-baseline justify-between gap-2 border-t border-rule pt-2">
              <dt className="text-[11.5px] text-muted">Connected clients</dt>
              <dd className="data-num text-[13px] font-semibold">{redis.connected_clients ?? "—"}</dd>
            </div>
            <div className="flex items-baseline justify-between gap-2 border-t border-rule pt-2">
              <dt className="text-[11.5px] text-muted">Keys</dt>
              <dd className="data-num text-[13px] font-semibold">{redis.keys ?? "—"}</dd>
            </div>
            <div className="flex items-baseline justify-between gap-2 border-t border-rule pt-2">
              <dt className="text-[11.5px] text-muted">Version</dt>
              <dd className="font-mono text-[11px] text-ink-soft">{redis.version ?? "—"}</dd>
            </div>
          </dl>

          {redis.status !== "ok" && redis.reason ? (
            <Notice tone="warning" className="mt-3" title="Cache metrics are unavailable">
              {redis.reason}
            </Notice>
          ) : null}
          <p className="mt-3 text-[10px] leading-snug text-muted">
            Redis is optional in local development. When unavailable, rate limiting falls back to per-process
            memory; the API reports that state rather than presenting an empty cache as healthy.
          </p>
        </section>
      </div>

      <div className="mt-4 grid gap-2 border border-rule bg-panel/45 p-4 text-[10.5px] leading-relaxed text-muted sm:grid-cols-2">
        <p>
          Database size is allocated storage reported by PostgreSQL, not remaining capacity. It includes indexes and
          PostGIS reference data.
        </p>
        <p>
          Storage free space is for the filesystem backing the media directory as seen by the API container. It can
          include other data on the same filesystem and is not a per-volume quota.
        </p>
      </div>
    </div>
  );
}
