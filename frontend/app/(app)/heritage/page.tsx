"use client";

import { useMemo, useState } from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { ArrowUpRight, BookOpen, Headphones, ShieldQuestion } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { formatDistance, formatDurationRange } from "@/lib/format";
import type { HeritageRouteSummary } from "@/lib/types";
import { ButtonLink, ErrorNote, Notice, Skeleton } from "@/components/ui";
import { cn } from "@/lib/cn";

interface ThemesResponse {
  themes: Array<{ slug: string; name: string; route_count: number }>;
}

export default function HeritageIndexPage() {
  const [theme, setTheme] = useState<string | null>(null);
  const routesQuery = useQuery({
    queryKey: ["heritage-routes"],
    queryFn: () => apiFetch<{ items: HeritageRouteSummary[] }>("/api/v1/heritage/routes", { auth: false }),
  });
  const themesQuery = useQuery({
    queryKey: ["heritage-themes"],
    queryFn: () => apiFetch<ThemesResponse>("/api/v1/heritage/themes", { auth: false }),
  });
  const routes = useMemo(() => {
    const items = routesQuery.data?.items ?? [];
    return theme ? items.filter((route) => route.themes.includes(theme)) : items;
  }, [routesQuery.data, theme]);

  return (
    <div>
      <div className="grid gap-6 border-b border-rule pb-7 lg:grid-cols-[minmax(0,1fr)_340px]">
        <div>
          <h1 className="page-title max-w-[14ch]">Heritage on two wheels</h1>
          <p className="mt-3 max-w-[66ch] text-[15px] leading-relaxed text-ink-soft">
            Slow neighbourhood loops with sourced stories. Each stop separates factual content from editorial
            interpretation, lists its sources, and unlocks audio only after you have stopped at the stop.
          </p>
          <div className="mt-4 flex flex-wrap gap-2">
            <span className="chip chip-path">
              <BookOpen size={12} aria-hidden /> Source list per stop
            </span>
            <span className="chip">
              <Headphones size={12} aria-hidden /> Audio gated by stop
            </span>
            <span className="chip">
              <ShieldQuestion size={12} aria-hidden /> Factual / editorial separated
            </span>
          </div>
        </div>
        <div className="border border-rule bg-panel/45 p-4">
          <p className="text-[12.5px] font-semibold text-ink">The no-screen rule</p>
          <p className="mt-1 text-[12px] leading-relaxed text-muted">
            Review the story before departure or after stopping. The active ride shows only the next stop and a single
            arrival control; narrative, images and audio require an explicit tap while stopped.
          </p>
          <div className="mt-3 border-t border-rule pt-2 text-[11px] leading-snug text-muted">
            Audio is synthetic narration from the reviewed transcript in this demo, not a human recording.
          </div>
        </div>
      </div>

      <div className="flex flex-wrap items-center gap-1.5 py-4">
        <button
          type="button"
          onClick={() => setTheme(null)}
          className={cn(
            "min-h-[32px] rounded-[2px] border px-2.5 text-[11.5px] font-semibold",
            theme === null ? "border-ink bg-ink text-surface" : "border-rule bg-surface text-ink-soft",
          )}
          aria-pressed={theme === null}
        >
          All themes
        </button>
        {themesQuery.data?.themes.map((item) => (
          <button
            key={item.slug}
            type="button"
            onClick={() => setTheme(theme === item.slug ? null : item.slug)}
            className={cn(
              "min-h-[32px] rounded-[2px] border px-2.5 text-[11.5px] font-semibold",
              theme === item.slug ? "border-ink bg-ink text-surface" : "border-rule bg-surface text-ink-soft",
            )}
            aria-pressed={theme === item.slug}
          >
            {item.name} <span className="ml-1 font-normal opacity-70">{item.route_count}</span>
          </button>
        ))}
      </div>

      {routesQuery.isError ? <ErrorNote error={routesQuery.error} /> : null}
      {routesQuery.isLoading ? (
        <div className="space-y-3">
          <Skeleton className="h-40 w-full" />
          <Skeleton className="h-40 w-full" />
        </div>
      ) : null}
      {!routesQuery.isLoading && !routes.length ? (
        <div className="border border-dashed border-rule-strong p-6">
          <h2 className="section-title">No heritage route matches that theme</h2>
          <p className="mt-1 text-[13px] text-muted">Clear the theme filter or explore the map for all published stops.</p>
          <ButtonLink href="/explore" variant="secondary" size="sm" className="mt-3">
            Open map explorer
          </ButtonLink>
        </div>
      ) : null}
      <div className="border-t border-rule">
        {routes.map((route, index) => (
          <article key={route.id} className="grid gap-4 border-b border-rule py-5 lg:grid-cols-[minmax(0,1fr)_260px] lg:gap-8">
            <div className="min-w-0">
              <h2 className="text-[26px] font-bold leading-tight tracking-[-0.03em] text-ink">
                <Link href={`/heritage/${route.id}`} className="hover:underline hover:decoration-rule-strong hover:underline-offset-4">
                  {route.title}
                </Link>
              </h2>
              <div className="mt-2 flex flex-wrap items-center gap-2">
                <span className="h-[3px] w-8 bg-path" aria-hidden />
                <span className="text-[10.5px] font-semibold uppercase tracking-[0.08em] text-muted">
                  {route.is_loop ? "Loop" : "Point to point"} · {route.stop_count} stops · {route.story_count} stories
                </span>
                {route.data_status === "demo_fixture" ? <span className="chip chip-ochre">Demo fixture</span> : null}
              </div>
              <p className="mt-2 max-w-[68ch] text-[13.5px] leading-relaxed text-ink-soft">{route.summary}</p>
              <div className="mt-2 flex flex-wrap gap-1.5">
                {route.themes.map((item) => (
                  <span key={item} className="chip">
                    {item.replaceAll("-", " ")}
                  </span>
                ))}
              </div>
              {route.evidence_summary ? (
                <p className="mt-3 flex max-w-[72ch] items-start gap-1.5 text-[11.5px] leading-relaxed text-muted">
                  <ShieldQuestion size={13} className="mt-0.5 flex-none" aria-hidden />
                  {route.evidence_summary}
                </p>
              ) : null}
            </div>
            <div className="flex flex-col justify-between gap-3 lg:border-l lg:border-rule lg:pl-5">
              <dl className="grid grid-cols-2 gap-x-4 gap-y-2">
                <div>
                  <dt className="data-label">Distance</dt>
                  <dd className="data-num mt-0.5 text-[18px] font-semibold">{formatDistance(route.distance_m)}</dd>
                </div>
                <div>
                  <dt className="data-label">Planning time</dt>
                  <dd className="data-num mt-0.5 text-[14px] font-semibold">
                    {formatDurationRange(route.duration_min_low, route.duration_min_high)}
                  </dd>
                </div>
              </dl>
              <Link
                href={`/heritage/${route.id}`}
                className="inline-flex min-h-[40px] items-center gap-1.5 text-[12.5px] font-semibold text-ink underline decoration-rule-strong underline-offset-4 hover:decoration-ink"
              >
                Open the stop sequence
                <ArrowUpRight size={14} aria-hidden />
              </Link>
            </div>
          </article>
        ))}
      </div>
      <div className="pt-5">
        <Link href="/" className="link-underline text-[12.5px] font-semibold text-ink-soft">
          Back home
        </Link>
      </div>
    </div>
  );
}
