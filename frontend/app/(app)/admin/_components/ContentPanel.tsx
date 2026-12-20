"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { apiFetch } from "@/lib/api";
import { formatDateTime } from "@/lib/format";
import type { AdminContentResponse } from "@/lib/types";
import { ErrorNote, Skeleton } from "@/components/ui";

export function ContentPanel() {
  const contentQuery = useQuery({
    queryKey: ["admin-content"],
    queryFn: () => apiFetch<AdminContentResponse>("/api/v1/admin/content"),
  });

  if (contentQuery.isLoading) return <Skeleton className="h-64 w-full" />;
  if (contentQuery.isError) return <ErrorNote error={contentQuery.error} />;

  return (
    <div>
      <h1 className="page-title">Content inventory</h1>
      <p className="mt-2 max-w-[72ch] text-[12px] text-muted">
        Routes keep their route-version ID and evidence list. Published content must keep source attribution. This
        list shows the current status; use the route detail page or editor endpoints to revise content.
      </p>
      <div className="mt-3 overflow-x-auto border border-rule">
        <table className="w-full min-w-[720px] border-collapse text-left text-[12px]">
          <thead className="bg-panel">
            <tr>
              <th className="px-3 py-2 font-semibold">Route</th>
              <th className="px-3 py-2 font-semibold">Kind</th>
              <th className="px-3 py-2 font-semibold">Status</th>
              <th className="px-3 py-2 font-semibold">Evidence</th>
              <th className="px-3 py-2 font-semibold">Updated</th>
            </tr>
          </thead>
          <tbody>
            {contentQuery.data?.items.map((route) => (
              <tr key={route.id} className="border-t border-rule">
                <td className="px-3 py-2">
                  <Link href={`/routes/${route.id}`} className="font-semibold text-ink hover:underline">
                    {route.title}
                  </Link>
                  {route.is_demo ? <span className="chip chip-ochre ml-2">Demo</span> : null}
                </td>
                <td className="px-3 py-2 text-muted">{route.kind}</td>
                <td className="px-3 py-2">
                  <span className="chip">{route.status.replaceAll("_", " ")}</span>
                </td>
                <td className="max-w-[340px] px-3 py-2 text-[10.5px] leading-snug text-muted">
                  {route.evidence_summary?.slice(0, 190) ?? "No summary"}
                </td>
                <td className="px-3 py-2 text-[10.5px] text-muted">{formatDateTime(route.updated_at)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
