"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { ArrowUpRight, Binoculars, Eye, Leaf, ShieldQuestion } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { formatDistance, formatDurationRange } from "@/lib/format";
import type { RouteSummary } from "@/lib/types";
import { ButtonLink, ErrorNote, Skeleton } from "@/components/ui";
import { cn } from "@/lib/cn";

interface NatureRouteItem {
  id: string;
  slug: string | null;
  title: string;
  summary: string;
  themes: string[];
  distance_m: number | null;
  duration_min_low: number | null;
  duration_min_high: number | null;
  stop_count: number;
  evidence_summary: string | null;
  route_version_id: string;
  data_status: string;
  sensitive_location_policy: string;
}

export default function NatureIndexPage() {
  const routesQuery = useQuery({
    queryKey: ["nature-routes"],
    queryFn: () => apiFetch<{ items: NatureRouteItem[] }>("/api/v1/nature/routes", { auth: false }),
  });
  const themesQuery = useQuery({
    queryKey: ["nature-themes"],
    queryFn: () => apiFetch<{ themes: Array<{ slug: string; name: string; route_count: number }> }>("/api/v1/nature/themes", { auth: false }),
  });
  const observationsQuery = useQuery({
    queryKey: ["nature-observations-home"],
    queryFn: () => apiFetch<{ items: Array<{ id: string; note: string; category: { name: string } | null; status_label: string; public_area_label: string | null }>; policy: Record<string, string> }>("/api/v1/nature/observations?limit=4", { auth: false }),
  });
  const routes = routesQuery.data?.items ?? [];

  return (
    <div>
      <div className="grid gap-6 border-b border-rule pb-7 lg:grid-cols-[minmax(0,1fr)_340px]">
        <div>
          <h1 className="page-title max-w-[15ch]">Nature, at stopping pace</h1>
          <p className="mt-3 max-w-[68ch] text-[15px] leading-relaxed text-ink-soft">
            Low-pressure loops built around stop-and-observe places. Navigation pauses at each stop, the observation
            prompt appears, and your note can stay private or enter a moderated public log. Sensitive wildlife
            locations are never published.
          </p>
          <div className="mt-4 flex flex-wrap gap-2">
            <span className="chip chip-park">
              <Binoculars size={12} aria-hidden /> Stop and observe
            </span>
            <span className="chip">
              <Eye size={12} aria-hidden /> Approximate public locations
            </span>
            <span className="chip">
              <Leaf size={12} aria-hidden /> Conservation guidance
            </span>
          </div>
        </div>
        <div className="border border-rule bg-panel/45 p-4">
          <p className="text-[12.5px] font-semibold text-ink">What gets published</p>
          <p className="mt-1 text-[12px] leading-relaxed text-muted">
            A public observation needs the observation-publication consent and passes a moderation queue. Exact
            coordinates stay visible only to you and moderators; a sensitive category uses a coarse zone.
          </p>
          <Link href="/profile" className="mt-2 inline-block link-underline text-[11.5px] font-semibold text-ink-soft">
            Review consent settings
          </Link>
        </div>
      </div>

      <div className="flex flex-wrap items-center gap-1.5 py-4">
        {themesQuery.data?.themes.map((theme) => (
          <span key={theme.slug} className="chip chip-park">
            {theme.name}
          </span>
        ))}
      </div>

      {routesQuery.isError ? <ErrorNote error={routesQuery.error} /> : null}
      {routesQuery.isLoading ? (
        <div className="space-y-3">
          <Skeleton className="h-36 w-full" />
          <Skeleton className="h-36 w-full" />
        </div>
      ) : null}
      <div className="border-t border-rule">
        {routes.map((route) => (
          <article key={route.id} className="grid gap-4 border-b border-rule py-5 lg:grid-cols-[minmax(0,1fr)_250px] lg:gap-8">
            <div className="min-w-0">
              <h2 className="text-[25px] font-bold leading-tight tracking-[-0.03em]">
                <Link href={`/nature/${route.id}`} className="hover:underline hover:decoration-rule-strong hover:underline-offset-4">
                  {route.title}
                </Link>
              </h2>
              <div className="mt-2 flex flex-wrap items-center gap-2">
                <span className="h-[3px] w-8 bg-park" aria-hidden />
                <span className="data-label">{route.stop_count} stop-and-observe places</span>
                {route.data_status === "demo_fixture" ? <span className="chip chip-ochre">Demo fixture</span> : null}
              </div>
              <p className="mt-2 max-w-[70ch] text-[13.5px] leading-relaxed text-ink-soft">{route.summary}</p>
              <div className="mt-2 flex flex-wrap gap-1.5">
                {route.themes.map((theme) => (
                  <span key={theme} className="chip chip-park">
                    {theme.replaceAll("-", " ")}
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
                  <dd className="data-num mt-0.5 text-[14px] font-semibold">{formatDurationRange(route.duration_min_low, route.duration_min_high)}</dd>
                </div>
              </dl>
              <Link href={`/nature/${route.id}`} className="inline-flex items-center gap-1 text-[12.5px] font-semibold text-ink">
                Open stop-and-observe route <ArrowUpRight size={14} aria-hidden />
              </Link>
            </div>
          </article>
        ))}
      </div>

      <section className="grid gap-5 py-7 lg:grid-cols-[minmax(0,1fr)_340px]">
        <div>
          <h2 className="section-title">Recent public observations</h2>
          <p className="mt-1 max-w-[65ch] text-[12px] leading-relaxed text-muted">
            Approved observations only. Each shows an approximate location and a review label; approval is moderation,
            not independent species verification.
          </p>
          <div className="mt-3 border-t border-rule">
            {observationsQuery.isLoading ? <Skeleton className="mt-2 h-24 w-full" /> : null}
            {observationsQuery.data?.items.map((observation) => (
              <div key={observation.id} className="border-b border-rule py-3">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="chip chip-park">{observation.category?.name ?? "Observation"}</span>
                  <span className="chip">{observation.public_area_label ?? "Approximate area"}</span>
                  <span className="text-[10.5px] font-semibold uppercase tracking-[0.07em] text-park">{observation.status_label.replaceAll("_", " ")}</span>
                </div>
                <p className="mt-1.5 max-w-[75ch] text-[12.5px] leading-relaxed text-ink-soft">{observation.note}</p>
              </div>
            ))}
            {!observationsQuery.isLoading && !observationsQuery.data?.items.length ? (
              <p className="py-3 text-[12.5px] text-muted">No approved observations yet. Public notes are moderated before they appear.</p>
            ) : null}
          </div>
        </div>
        <div className="border border-rule bg-surface p-4">
          <h2 className="flex items-center gap-2 text-[14px] font-semibold">
            <ShieldQuestion size={15} className="text-park" aria-hidden /> Responsible observation
          </h2>
          <ul className="mt-2 space-y-1.5 text-[12px] leading-relaxed text-muted">
            <li>Observe from a distance; use binoculars instead of approaching.</li>
            <li>Never feed wildlife or leave food in the open.</li>
            <li>Do not publish nests, roosts or protected-species coordinates.</li>
            <li>Stay on designated paths; dismount where signs require.</li>
          </ul>
          <ButtonLink href="/nature" variant="secondary" size="sm" className="mt-3">
            Browse routes
          </ButtonLink>
        </div>
      </section>
      <div className="flex flex-wrap gap-3 border-t border-rule pt-4">
        <Link href="/explore" className="link-underline text-[12.5px] font-semibold text-ink-soft">
          Open map explorer
        </Link>
        <Link href="/" className="link-underline text-[12.5px] font-semibold text-ink-soft">
          Back home
        </Link>
      </div>
    </div>
  );
}
