"use client";

import Link from "next/link";
import { ArrowUpRight, CircleAlert, MapPin, ShieldQuestion } from "lucide-react";
import type { RouteSection, RouteStop, RouteSummary } from "@/lib/types";
import { ROUTE_KINDS } from "@/lib/evidence";
import { formatDistance, formatDurationRange } from "@/lib/format";
import { cn } from "@/lib/cn";
import { EvidenceBadge, RouteRibbon } from "@/components/evidence";

export function MetricPlate({
  items,
  className,
}: {
  items: Array<{ label: string; value: React.ReactNode; note?: string }>;
  className?: string;
}) {
  return (
    <dl className={cn("metric-grid", className)}>
      {items.map((item) => (
        <div key={item.label} className="metric-cell">
          <dt className="data-label">{item.label}</dt>
          <dd className="mt-1">
            <span className="data-num block text-[19px] font-semibold leading-none text-ink">{item.value}</span>
            {item.note ? (
              <span className="mt-1 block text-[10.5px] leading-snug text-muted">{item.note}</span>
            ) : null}
          </dd>
        </div>
      ))}
    </dl>
  );
}

export function RouteKindChip({ kind }: { kind: RouteSummary["kind"] }) {
  const meta = ROUTE_KINDS[kind];
  return (
    <span className="inline-flex items-center gap-1.5 text-[11px] font-semibold text-ink-soft">
      <span className="h-[7px] w-[18px] rounded-[1px]" style={{ background: meta.colour }} aria-hidden />
      {meta.short}
    </span>
  );
}

export function RoutePlate({
  route,
  sections = [],
  stops = [],
  featured = false,
  className,
}: {
  route: RouteSummary;
  sections?: RouteSection[];
  stops?: RouteStop[];
  featured?: boolean;
  className?: string;
}) {
  const meta = ROUTE_KINDS[route.kind];
  const href = route.kind === "heritage" ? `/heritage/${route.id}` : route.kind === "nature" ? `/nature/${route.id}` : `/routes/${route.id}`;
  return (
    <article
      className={cn(
        "group relative grid gap-4 border-t-2 bg-surface px-4 py-5 sm:px-5",
        featured && "lg:grid-cols-[minmax(0,1.25fr)_minmax(240px,0.75fr)] lg:gap-8 lg:px-6 lg:py-6",
        className,
      )}
      style={{ borderTopColor: meta.colour }}
    >
      <div className="min-w-0">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <RouteKindChip kind={route.kind} />
          <span className="text-[10.5px] font-medium uppercase tracking-[0.08em] text-muted">
            {route.is_demo ? "Demo fixture" : "Published route"}
          </span>
        </div>
        <h3 className={cn("mt-2 font-bold leading-[1.05] tracking-[-0.025em] text-ink", featured ? "text-[28px] sm:text-[34px]" : "text-[20px]")}>
          <Link href={href} className="hover:underline hover:decoration-rule-strong hover:underline-offset-4">
            {route.title}
          </Link>
        </h3>
        <p className={cn("mt-2 leading-relaxed text-ink-soft", featured ? "max-w-[58ch] text-[14.5px]" : "max-w-[65ch] text-[13px]")}>
          {route.summary}
        </p>
        {sections.length ? (
          <div className="mt-4">
            <RouteRibbon
              sections={sections}
              stops={stops}
              geometry={route.geometry}
              colour={meta.colour}
              height={featured ? 90 : 74}
              showStopLabels={featured}
              animate={featured}
            />
          </div>
        ) : (
          <div className="mt-4 flex h-[58px] items-center" aria-hidden>
            <div className="relative h-[4px] w-full bg-rule">
              <span className="absolute inset-y-0 left-0 w-[72%]" style={{ background: meta.colour }} />
              <span className="absolute left-[24%] top-1/2 h-2.5 w-2.5 -translate-y-1/2 rounded-full border-2 border-ink bg-surface" />
              <span className="absolute left-[58%] top-1/2 h-2.5 w-2.5 -translate-y-1/2 rounded-full border-2 border-ink bg-surface" />
              <span className="absolute right-0 top-1/2 h-2.5 w-2.5 -translate-y-1/2 border border-ink bg-surface" />
            </div>
          </div>
        )}
      </div>
      <div className={cn("flex min-w-0 flex-col justify-between gap-3", featured ? "lg:border-l lg:border-rule lg:pl-6" : "")}>
        <div>
          <dl className={cn("grid gap-x-5 gap-y-2 text-[12px]", featured ? "grid-cols-2" : "grid-cols-2")}>
            <div>
              <dt className="data-label">Distance</dt>
              <dd className="data-num mt-0.5 text-[17px] font-semibold text-ink">{formatDistance(route.distance_m)}</dd>
            </div>
            <div>
              <dt className="data-label">Planning time</dt>
              <dd className="data-num mt-0.5 text-[17px] font-semibold text-ink">
                {formatDurationRange(route.estimated_duration_min_low, route.estimated_duration_min_high)}
              </dd>
            </div>
            <div>
              <dt className="data-label">Stops</dt>
              <dd className="data-num mt-0.5 text-[17px] font-semibold text-ink">{stops.length || "—"}</dd>
            </div>
            <div>
              <dt className="data-label">Version</dt>
              <dd className="mt-0.5 truncate font-mono text-[11px] text-muted" title={route.route_version_id}>
                {route.route_version_id.slice(0, 8)}
              </dd>
            </div>
          </dl>
          {route.evidence_summary ? (
            <div className="mt-3 border-t border-rule pt-2.5">
              <p className="flex items-start gap-1.5 text-[11.5px] leading-relaxed text-muted">
                <ShieldQuestion size={13} className="mt-0.5 flex-none" aria-hidden />
                <span>{route.evidence_summary}</span>
              </p>
            </div>
          ) : null}
        </div>
        <Link
          href={href}
          className="inline-flex min-h-[40px] items-center gap-1.5 self-start text-[13px] font-semibold text-ink underline decoration-rule-strong decoration-1 underline-offset-4 hover:decoration-ink"
        >
          Review this route
          <ArrowUpRight size={15} aria-hidden />
        </Link>
      </div>
    </article>
  );
}

export function RouteRow({ route }: { route: RouteSummary }) {
  const meta = ROUTE_KINDS[route.kind];
  const href = route.kind === "heritage" ? `/heritage/${route.id}` : route.kind === "nature" ? `/nature/${route.id}` : `/routes/${route.id}`;
  return (
    <Link
      href={href}
      className="group grid grid-cols-[auto_minmax(0,1fr)_auto] items-start gap-3 border-t border-rule py-3.5 transition-colors hover:bg-surface/70"
    >
      <span className="mt-1.5 block h-[3px] w-8 rounded-[1px]" style={{ background: meta.colour }} aria-hidden />
      <span className="min-w-0">
        <span className="flex flex-wrap items-baseline gap-x-2 gap-y-0.5">
          <span className="text-[15px] font-semibold leading-tight text-ink">{route.title}</span>
          <span className="text-[11px] font-medium text-muted">{meta.short}</span>
        </span>
        <span className="mt-1 block text-[12.5px] leading-snug text-muted">
          {formatDistance(route.distance_m)} · {formatDurationRange(route.estimated_duration_min_low, route.estimated_duration_min_high)}
          {route.evidence_summary ? ` · ${firstSentences(route.evidence_summary, 2)}` : ""}
        </span>
      </span>
      <ArrowUpRight size={16} className="mt-1.5 text-muted transition-transform group-hover:-translate-y-0.5 group-hover:text-ink" aria-hidden />
    </Link>
  );
}

export function StopsList({
  stops,
  hrefBuilder,
  emptyLabel = "No stops are published for this route yet.",
}: {
  stops: RouteStop[];
  hrefBuilder?: (stop: RouteStop, index: number) => string;
  emptyLabel?: string;
}) {
  if (!stops.length) {
    return <p className="border-t border-rule py-4 text-[13px] text-muted">{emptyLabel}</p>;
  }
  return (
    <ol className="border-t border-rule">
      {stops.map((stop, index) => {
        const content = (
          <>
            <span className="data-num grid h-7 w-7 flex-none place-items-center rounded-full border border-rule-strong bg-surface text-[11px] font-semibold text-ink">
              {stop.sequence}
            </span>
            <span className="min-w-0">
              <span className="flex flex-wrap items-baseline gap-2">
                <span className="text-[14.5px] font-semibold leading-snug text-ink">{stop.title}</span>
                <span className="text-[10.5px] font-medium uppercase tracking-[0.06em] text-muted">
                  {stop.stop_kind.replaceAll("_", " ")}
                </span>
              </span>
              {stop.description ? (
                <span className="mt-0.5 block text-[13px] leading-relaxed text-muted">{stop.description}</span>
              ) : null}
              {stop.safe_stop ? (
                <span className="mt-1 inline-flex items-center gap-1 text-[11px] font-medium text-park">
                  <MapPin size={11} aria-hidden /> Listed as a designated stopping place
                </span>
              ) : stop.stopping_guidance ? (
                <span className="mt-1 flex items-start gap-1 text-[11px] leading-snug text-muted">
                  <CircleAlert size={11} className="mt-0.5 flex-none" aria-hidden />
                  {stop.stopping_guidance}
                </span>
              ) : null}
            </span>
          </>
        );
        return (
          <li key={stop.id} className="border-b border-rule last:border-b-0">
            {hrefBuilder ? (
              <Link href={hrefBuilder(stop, index)} className="flex gap-3 py-3.5 pr-2 hover:bg-surface/60">
                {content}
              </Link>
            ) : (
              <div className="flex gap-3 py-3.5 pr-2">{content}</div>
            )}
          </li>
        );
      })}
    </ol>
  );
}

function firstSentences(text: string, count: number): string {
  const sentences = text.split(/(?<=[.!?])\s+/).filter(Boolean);
  return sentences.slice(0, count).join(" ");
}

export function EvidenceSummary({ summary }: { summary: string | null }) {
  if (!summary) return null;
  return (
    <div className="flex items-start gap-2.5 border border-rule bg-panel/60 px-3 py-2.5">
      <ShieldQuestion size={16} className="mt-0.5 flex-none text-ink-soft" aria-hidden />
      <p className="text-[12.5px] leading-relaxed text-ink-soft">{summary}</p>
    </div>
  );
}

export function CategoryBadges({ sections }: { sections: RouteSection[] }) {
  const categories = Array.from(new Set(sections.map((section) => section.source_category).filter(Boolean)));
  if (!categories.length) return null;
  return (
    <div className="flex flex-wrap gap-1.5">
      {categories.map((category) => (
        <EvidenceBadge key={category} category={category} compact />
      ))}
    </div>
  );
}
