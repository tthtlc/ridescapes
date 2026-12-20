"use client";

import { useQuery } from "@tanstack/react-query";
import { apiFetch } from "@/lib/api";
import { formatDateTime } from "@/lib/format";
import type { AdminDataSourcesResponse, AdminImportsResponse } from "@/lib/types";
import { ErrorNote, Skeleton } from "@/components/ui";
import { cn } from "@/lib/cn";

export function DataPanel() {
  const sourcesQuery = useQuery({
    queryKey: ["admin-data-sources"],
    queryFn: () => apiFetch<AdminDataSourcesResponse>("/api/v1/admin/data-sources"),
  });
  const importsQuery = useQuery({
    queryKey: ["admin-imports"],
    queryFn: () => apiFetch<AdminImportsResponse>("/api/v1/admin/imports"),
  });

  return (
    <div className="space-y-5">
      <div>
        <h1 className="page-title">Data &amp; imports</h1>
        <p className="mt-2 max-w-[72ch] text-[12px] leading-relaxed text-muted">
          Source attribution, import provenance and validation failures for every dataset shown to riders.
        </p>
      </div>
      <section>
        <h2 className="section-title">Data sources</h2>
        <p className="mt-1 max-w-[72ch] text-[12px] leading-relaxed text-muted">
          Source attribution, licences and limitations are shown to users per feature. Planning layers stay separate
          from the operational network; OSM and LTA lamp data are never merged.
        </p>
        {sourcesQuery.isLoading ? <Skeleton className="mt-2 h-48 w-full" /> : null}
        {sourcesQuery.isError ? <ErrorNote error={sourcesQuery.error} /> : null}
        <div className="mt-2 overflow-x-auto border border-rule">
          <table className="w-full min-w-[720px] border-collapse text-left text-[12px]">
            <thead className="bg-panel">
              <tr>
                <th className="px-3 py-2 font-semibold">Source</th>
                <th className="px-3 py-2 font-semibold">Publisher</th>
                <th className="px-3 py-2 font-semibold">Dataset</th>
                <th className="px-3 py-2 font-semibold">Licence</th>
                <th className="px-3 py-2 font-semibold">Status</th>
              </tr>
            </thead>
            <tbody>
              {sourcesQuery.data?.items.map((source) => (
                <tr key={source.id} className="border-t border-rule">
                  <td className="px-3 py-2">
                    <p className="font-semibold text-ink">{source.name}</p>
                    {source.limitations ? (
                      <p className="mt-0.5 text-[10px] leading-snug text-muted">{source.limitations.slice(0, 150)}</p>
                    ) : null}
                  </td>
                  <td className="px-3 py-2 text-muted">{source.publisher}</td>
                  <td className="px-3 py-2 font-mono text-[10px] text-muted">{source.dataset_id ?? "—"}</td>
                  <td className="px-3 py-2 text-muted">{source.license ?? "—"}</td>
                  <td className="px-3 py-2">
                    <span className={cn("chip", source.is_official ? "chip-park" : "")}>
                      {source.is_official ? "Official" : "Supplementary"}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
      <section>
        <h2 className="section-title">Import jobs</h2>
        <p className="mt-1 max-w-[72ch] text-[12px] text-muted">
          Every import records checksum, source version, retrieval time, validation errors and provenance. Partially
          failed path versions are not activated for routing.
        </p>
        {importsQuery.isLoading ? <Skeleton className="mt-2 h-40 w-full" /> : null}
        {importsQuery.isError ? <ErrorNote error={importsQuery.error} /> : null}
        <div className="mt-2 border-t border-rule">
          {importsQuery.data?.items.map((job) => (
            <div
              key={job.id}
              className="grid gap-2 border-b border-rule py-2.5 sm:grid-cols-[minmax(0,1fr)_auto] sm:items-start"
            >
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <span className="chip">{job.adapter}</span>
                  <span
                    className={cn(
                      "chip",
                      job.status === "succeeded" ? "chip-park" : job.status === "failed" ? "chip-ochre" : "",
                    )}
                  >
                    {job.status}
                  </span>
                  <span className="text-[10px] text-muted">{job.version_label ?? "unlabelled"}</span>
                </div>
                <p className="mt-1 text-[11px] text-muted">
                  {job.records_total} records · {job.records_created} created · {job.records_failed} failed ·{" "}
                  {job.finished_at ? formatDateTime(job.finished_at) : formatDateTime(job.created_at)}
                </p>
                {job.validation_errors?.length ? (
                  <details className="mt-1 text-[10.5px] text-danger">
                    <summary className="cursor-pointer font-semibold">Validation errors</summary>
                    <pre className="mt-1 max-h-[120px] overflow-auto whitespace-pre-wrap font-mono text-[10px]">
                      {JSON.stringify(job.validation_errors.slice(0, 5), null, 2)}
                    </pre>
                  </details>
                ) : null}
              </div>
            </div>
          ))}
          {!importsQuery.isLoading && !importsQuery.data?.items.length ? (
            <p className="py-3 text-[12px] text-muted">No import jobs recorded.</p>
          ) : null}
        </div>
      </section>
    </div>
  );
}
