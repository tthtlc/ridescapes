"use client";

import { useId, useMemo } from "react";
import { CircleHelp } from "lucide-react";
import { cn } from "@/lib/cn";
import { EVIDENCE, evidenceMeta, statusLabel } from "@/lib/evidence";
import { projectFraction } from "@/lib/geo";
import type { LineStringGeometry, PointGeometry, RouteSection } from "@/lib/types";

function patternStyle(meta: (typeof EVIDENCE)[string]): React.CSSProperties {
  switch (meta.pattern) {
    case "hatch":
      return {
        backgroundColor: `color-mix(in srgb, ${meta.colour} 22%, var(--surface))`,
        backgroundImage: `repeating-linear-gradient(-45deg, ${meta.colour} 0 2px, transparent 2px 7px)`,
      };
    case "dots":
      return {
        backgroundColor: `color-mix(in srgb, ${meta.colour} 22%, var(--surface))`,
        backgroundImage: `radial-gradient(${meta.colour} 1.2px, transparent 1.2px)`,
        backgroundSize: "5px 5px",
      };
    case "grid":
      return {
        backgroundColor: `color-mix(in srgb, ${meta.colour} 30%, var(--surface))`,
        backgroundImage: `linear-gradient(${meta.colour} 1px, transparent 1px), linear-gradient(90deg, ${meta.colour} 1px, transparent 1px)`,
        backgroundSize: "6px 6px",
      };
    case "dash":
      return {
        backgroundImage: `repeating-linear-gradient(90deg, ${meta.colour} 0 4px, transparent 4px 8px)`,
      };
    default:
      return { backgroundColor: meta.colour };
  }
}

export function EvidenceSwatch({ category, size = 12 }: { category: string; size?: number }) {
  const meta = evidenceMeta(category);
  return (
    <span
      className="inline-block flex-none rounded-[1px] border border-[color-mix(in_srgb,var(--ink)_18%,transparent)]"
      style={{ width: size, height: size, ...patternStyle(meta) }}
      aria-hidden
    />
  );
}

export function EvidenceBadge({
  category,
  status,
  compact = false,
  className,
  statusAction,
  statusActionLabel,
}: {
  category: string | null | undefined;
  status?: string | null;
  compact?: boolean;
  className?: string;
  /** When provided, the status text becomes a button that starts a review. */
  statusAction?: () => void;
  statusActionLabel?: string;
}) {
  const meta = evidenceMeta(category);
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-[2px] border border-rule bg-surface px-1.5 py-1 text-[11px] font-semibold leading-none text-ink-soft",
        className,
      )}
      title={`${meta.label}${status ? ` · ${statusLabel(status)}` : ""}`}
    >
      <EvidenceSwatch category={meta.key} size={10} />
      <span>{compact ? meta.shortLabel : meta.label}</span>
      {status ? (
        <>
          <span className="text-rule-strong" aria-hidden>
            /
          </span>
          {statusAction ? (
            <button
              type="button"
              onClick={statusAction}
              className="font-medium text-muted underline decoration-dotted underline-offset-2 hover:text-ink"
              aria-label={`Review ${meta.label}: ${statusLabel(status)}`}
            >
              {statusActionLabel ?? statusLabel(status)}
            </button>
          ) : (
            <span className="font-medium text-muted">{statusLabel(status)}</span>
          )}
        </>
      ) : null}
    </span>
  );
}

export function EvidenceLegend({ compact = false }: { compact?: boolean }) {
  const items = Object.values(EVIDENCE);
  return (
    <div className={cn("grid gap-2", compact ? "grid-cols-1" : "sm:grid-cols-2")}>
      {items.map((meta) => (
        <div key={meta.key} className="flex items-start gap-2.5">
          <span className="mt-1">
            <EvidenceSwatch category={meta.key} size={12} />
          </span>
          <div className="min-w-0">
            <p className="text-[12px] font-semibold leading-tight text-ink">{meta.label}</p>
            {!compact ? <p className="mt-0.5 text-[11.5px] leading-snug text-muted">{meta.description}</p> : null}
          </div>
        </div>
      ))}
    </div>
  );
}

export function EvidenceKey({ className }: { className?: string }) {
  return (
    <details className={cn("group relative", className)}>
      <summary className="flex min-h-[32px] cursor-pointer list-none items-center gap-1.5 rounded-[2px] px-1.5 text-[11.5px] font-semibold text-ink-soft hover:bg-panel [&::-webkit-details-marker]:hidden">
        <CircleHelp size={14} aria-hidden />
        What the line means
      </summary>
      <div className="absolute right-0 z-50 mt-2 w-[320px] rounded-[3px] border border-rule bg-surface p-3.5 shadow-[var(--shadow-soft)]">
        <p className="mb-2 text-[12px] font-semibold text-ink">Evidence categories</p>
        <EvidenceLegend compact />
        <p className="mt-3 border-t border-rule pt-2 text-[11.5px] leading-snug text-muted">
          A mapped line is not a safety, accessibility or traffic assessment. Missing data means unknown.
        </p>
      </div>
    </details>
  );
}

function sectionPattern(
  meta: (typeof EVIDENCE)[string],
  id: string,
): React.ReactNode {
  if (meta.pattern === "solid") return null;
  if (meta.pattern === "hatch") {
    return (
      <pattern id={id} width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
        <rect width="7" height="7" fill={meta.colour} fillOpacity="0.22" />
        <line x1="0" y1="0" x2="0" y2="7" stroke={meta.colour} strokeWidth="2" strokeOpacity="0.78" />
      </pattern>
    );
  }
  if (meta.pattern === "dots") {
    return (
      <pattern id={id} width="5" height="5" patternUnits="userSpaceOnUse">
        <rect width="5" height="5" fill={meta.colour} fillOpacity="0.2" />
        <circle cx="1.4" cy="1.4" r="1.05" fill={meta.colour} />
      </pattern>
    );
  }
  if (meta.pattern === "grid") {
    return (
      <pattern id={id} width="7" height="7" patternUnits="userSpaceOnUse">
        <rect width="7" height="7" fill={meta.colour} fillOpacity="0.25" />
        <path d="M0 0H7M0 0V7" stroke={meta.colour} strokeWidth="0.8" fill="none" strokeOpacity="0.75" />
      </pattern>
    );
  }
  return (
    <pattern id={id} width="8" height="8" patternUnits="userSpaceOnUse">
      <rect width="8" height="8" fill="transparent" />
      <line x1="0" y1="4" x2="4" y2="4" stroke={meta.colour} strokeWidth="2" />
    </pattern>
  );
}

export interface RibbonSection {
  sequence?: number;
  distance_m?: number | null;
  source_category?: string | null;
  evidence_status?: string | null;
  name?: string;
  section_kind?: string;
}

export function RouteRibbon({
  sections,
  stops = [],
  geometry,
  colour = "var(--ink)",
  height = 84,
  showStopLabels = true,
  animate = true,
  className,
  onSelectSection,
  selectedSection,
}: {
  sections: RibbonSection[];
  stops?: Array<{ id?: string; sequence: number; title: string; location: PointGeometry | null }>;
  geometry?: LineStringGeometry | null;
  colour?: string;
  height?: number;
  showStopLabels?: boolean;
  animate?: boolean;
  className?: string;
  onSelectSection?: (sequence: number) => void;
  selectedSection?: number | null;
}) {
  const id = useId().replace(/[:]/g, "");
  const width = 1000;
  const lineY = 36;
  const bandY = 53;
  const bandH = 15;
  const prepared = useMemo(() => {
    const usable = sections.filter((section) => (section.distance_m ?? 0) > 0);
    const total = usable.reduce((sum, section) => sum + (section.distance_m ?? 0), 0);
    const fallback = usable.length ? usable : [{ distance_m: 1, source_category: "manual_curation" }];
    const denominator = total || fallback.length;
    let cursor = 0;
    return fallback.map((section, index) => {
      const share = total ? (section.distance_m ?? 0) / denominator : 1 / fallback.length;
      const start = cursor;
      cursor += share;
      return { ...section, start, end: cursor, index };
    });
  }, [sections]);
  const stopFractions = useMemo(() => {
    return stops
      .map((stop) => {
        if (geometry && stop.location) {
          return {
            ...stop,
            fraction: projectFraction(geometry.coordinates, stop.location.coordinates),
          };
        }
        return { ...stop, fraction: 0.06 + (stop.sequence - 1) * 0.2 };
      })
      .sort((a, b) => a.fraction - b.fraction);
  }, [stops, geometry]);
  const stopCount = stopFractions.length;

  return (
    <div className={cn("relative w-full", className)}>
      <svg
        viewBox={`0 0 ${width} ${height}`}
        className="block h-auto w-full"
        role="img"
        aria-label={`Route ribbon with ${prepared.length} evidence sections${stopCount ? ` and ${stopCount} stops` : ""}`}
      >
        <defs>
          {prepared.map((section) => {
            const meta = evidenceMeta(section.source_category);
            return sectionPattern(meta, `${id}-p-${section.index}`) as React.ReactElement<unknown>;
          })}
        </defs>
        <line x1="0" y1={lineY} x2={width} y2={lineY} stroke="var(--rule)" strokeWidth="1" />
        {prepared.map((section) => {
          const x = section.start * width;
          const w = Math.max(1.5, (section.end - section.start) * width - 2);
          return (
            <g key={`line-${section.index}`}>
              <line
                x1={x}
                y1={lineY}
                x2={x + w}
                y2={lineY}
                stroke={colour}
                strokeWidth={selectedSection === section.sequence ? 6 : 4}
                className={cn("route-ribbon-line", animate && "route-ribbon-draw")}
                pathLength={1}
                strokeDasharray="1"
                style={{ animationDelay: `${section.index * 90}ms` }}
              />
              <rect
                x={x}
                y={bandY}
                width={w}
                height={bandH}
                fill={`url(#${id}-p-${section.index})`}
                className="evidence-segment route-ribbon-hit"
                tabIndex={onSelectSection ? 0 : -1}
                role={onSelectSection ? "button" : undefined}
                aria-label={`Section ${section.sequence ?? section.index + 1}: ${section.name ?? "Route section"} — ${evidenceMeta(section.source_category).label}`}
                onClick={() => section.sequence && onSelectSection?.(section.sequence)}
                onKeyDown={(event) => {
                  if ((event.key === "Enter" || event.key === " ") && section.sequence) {
                    event.preventDefault();
                    onSelectSection?.(section.sequence);
                  }
                }}
              >
                <title>
                  {section.name ?? `Section ${section.index + 1}`} · {evidenceMeta(section.source_category).label}
                  {section.evidence_status ? ` · ${statusLabel(section.evidence_status)}` : ""}
                </title>
              </rect>
              <line
                x1={x}
                y1={bandY - 3}
                x2={x}
                y2={bandY + bandH + 3}
                stroke="var(--surface)"
                strokeWidth="1"
              />
            </g>
          );
        })}
        <line x1="0" y1={bandY + bandH} x2={width} y2={bandY + bandH} stroke="var(--rule)" strokeWidth="1" />
        {stopFractions.map((stop) => {
          const x = Math.max(12, Math.min(width - 12, stop.fraction * width));
          const labelAbove = stop.sequence % 2 === 1;
          return (
            <g key={stop.id ?? stop.sequence}>
              <line
                x1={x}
                y1={labelAbove ? 22 : 42}
                x2={x}
                y2={labelAbove ? 30 : 50}
                stroke="var(--ink)"
                strokeWidth="1"
              />
              <circle
                cx={x}
                cy={lineY}
                r="5.2"
                fill="var(--surface)"
                stroke="var(--ink)"
                strokeWidth="2"
                className="stop-tick"
                tabIndex={-1}
              >
                <title>{stop.title}</title>
              </circle>
              {showStopLabels ? (
                <text
                  x={x}
                  y={labelAbove ? 16 : 70}
                  textAnchor="middle"
                  fontSize="9.5"
                  fontWeight="650"
                  fill="var(--muted)"
                  style={{ fontVariantNumeric: "tabular-nums" }}
                >
                  {stop.sequence}
                </text>
              ) : null}
            </g>
          );
        })}
        <rect x="0" y={lineY - 3.5} width="7" height="7" fill="var(--ink)" />
        <rect x={width - 7} y={lineY - 3.5} width="7" height="7" fill="var(--ink)" />
      </svg>
      <div className="mt-1 flex items-center justify-between gap-3 text-[10.5px] font-medium uppercase tracking-[0.08em] text-muted">
        <span>Start</span>
        <span>Evidence band</span>
        <span>Finish</span>
      </div>
    </div>
  );
}

export function EvidenceBand({
  sections,
  className,
  height = 14,
}: {
  sections: RibbonSection[];
  className?: string;
  height?: number;
}) {
  const id = useId().replace(/[:]/g, "");
  const prepared = useMemo(() => {
    const usable = sections.filter((section) => (section.distance_m ?? 0) > 0);
    if (!usable.length) return [{ distance_m: 1, source_category: "manual_curation", start: 0, end: 1, index: 0 }];
    const total = usable.reduce((sum, section) => sum + (section.distance_m ?? 0), 0);
    let cursor = 0;
    return usable.map((section, index) => {
      const share = (section.distance_m ?? 0) / total;
      const start = cursor;
      cursor += share;
      return { ...section, start, end: cursor, index };
    });
  }, [sections]);
  return (
    <div className={cn("flex h-full w-full overflow-hidden", className)} title="Evidence band">
      {prepared.map((section) => {
        const meta = evidenceMeta(section.source_category);
        return (
          <span
            key={section.index}
            className="block h-full min-w-[2px]"
            style={{ width: `${(section.end - section.start) * 100}%`, ...patternStyle(meta) }}
            title={`${section.name ?? "Section"} · ${meta.label}`}
            aria-label={`${section.name ?? "Section"}: ${meta.label}`}
          />
        );
      })}
    </div>
  );
}

export function SourceCitation({
  title,
  publisher,
  url,
  citation,
  accessedAt,
}: {
  title: string;
  publisher: string;
  url: string;
  citation?: string | null;
  accessedAt?: string | null;
}) {
  return (
    <li className="grid gap-0.5 border-t border-rule py-2.5 text-[13px] leading-snug first:border-t-0 first:pt-0">
      <a href={url} target="_blank" rel="noreferrer" className="link-underline font-semibold text-ink">
        {title}
      </a>
      <span className="text-muted">
        {publisher}
        {accessedAt ? ` · accessed ${new Date(accessedAt).toLocaleDateString("en-SG", { timeZone: "Asia/Singapore" })}` : ""}
      </span>
      {citation ? <span className="text-[12px] text-muted">{citation}</span> : null}
    </li>
  );
}
